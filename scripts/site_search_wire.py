"""Lossless, bounded transport for the existing thirteen public search fields.

This module does no I/O, search tokenization, normalization, or ranking. Version
2 stores ordered row arrays; only titles/text may reference two earlier complete
strings in the same row. The search engine receives the unchanged v1 records.
Version 3 stores columns and permits bounded whole-string backward references
within each row. The earlier transports retain their original functions.
"""
from __future__ import annotations

FIELDS = ("id", "scope", "title", "title_en", "url", "url_en", "date", "titles",
          "topics", "summary", "summary_en", "text", "headings")
COVERAGE = "Public titles, topics, summaries and study HTML headings/glossary terms; not full PDF text."
MAX_RECORDS = 10_000
MAX_INPUT_BYTES = 2 * 1024 * 1024
MAX_EXPANDED_UTF16_UNITS = 2 * 1024 * 1024
MAX_WIRE_BYTES = 8 * 1024 * 1024
SOURCES = {7: (2, 3), 11: (9, 10)}
MAX_FRAGMENTS_V3 = 25
# Encoder search limits affect compression only: oversized searches retain the
# original literal. They never omit a field or narrow the decoder's wire limits.
MAX_COMPACTION_CHARACTERS = 32_000
MAX_COMPACTION_STATES = 100_000


class WireError(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__("Invalid public search wire (" + code + ").")


def _require(condition, code):
    if not condition:
        raise WireError(code)


def _string_info(value):
    """JS UTF-16 length and compact JSON UTF-8 bytes including string quotes.

    JSON escapes isolated surrogate units; valid astral characters use four
    UTF-8 bytes/two UTF-16 units. No character or whitespace is transformed.
    """
    _require(isinstance(value, str), "string_type")
    _require(len(value) <= MAX_EXPANDED_UTF16_UNITS, "expanded_limit")
    units, size = len(value), 2
    for character in value:
        code = ord(character)
        units += code > 0xFFFF
        if character in {'"', "\\", "\b", "\f", "\n", "\r", "\t"}:
            size += 2
        elif code < 0x20 or 0xD800 <= code <= 0xDFFF:
            size += 6
        elif code < 0x80:
            size += 1
        elif code < 0x800:
            size += 2
        elif code < 0x10000:
            size += 3
        else:
            size += 4
        _require(units <= MAX_EXPANDED_UTF16_UNITS, "expanded_limit")
        _require(size <= MAX_WIRE_BYTES, "wire_limit")
    return units, size


def _json_size(value, maximum):
    """Count only already shape-validated data, without allocating JSON bytes."""
    size = 0
    def add(amount):
        nonlocal size
        size += amount
        _require(size <= maximum, "byte_limit")
    def visit(item):
        if isinstance(item, str):
            add(_string_info(item)[1])
        elif type(item) is int:
            add(len(str(item)))
        elif isinstance(item, list):
            add(2 + max(0, len(item) - 1))
            for part in item:
                visit(part)
        elif isinstance(item, dict):
            add(2 + max(0, len(item) - 1))
            for key, part in item.items():
                add(_string_info(key)[1] + 1); visit(part)
        else:
            raise WireError("json_type")
    visit(value)
    return size


def _records(records, coverage):
    _require(isinstance(records, list) and len(records) <= MAX_RECORDS, "record_limit")
    total = _string_info(coverage)[0]
    _require(total <= MAX_EXPANDED_UTF16_UNITS, "expanded_limit")
    for row in records:
        _require(isinstance(row, dict) and tuple(row) == FIELDS, "record_fields")
        for value in row.values():
            total += _string_info(value)[0]
            _require(total <= MAX_EXPANDED_UTF16_UNITS, "expanded_limit")
    return total


def _compact(value, values, sources):
    first, second = (values[index] for index in sources)
    if not first or not second:
        return value
    start = value.find(first)
    if start < 0:
        return value
    end = start + len(first)
    later = value.find(second, end)
    if later < 0:
        return value
    fragments = [value[:start], sources[0], value[end:later], sources[1], value[later + len(second):]]
    fragments = [part for part in fragments if part != ""]
    if (2 <= len(fragments) <= 5
            and _json_size(fragments, MAX_WIRE_BYTES) < _string_info(value)[1]):
        return fragments
    return value


def encode_records(records, coverage=COVERAGE):
    """Encode ordered v1 record dictionaries, preserving all string values."""
    _records(records, coverage)
    _json_size({"version": 1, "coverage": coverage, "records": records}, MAX_INPUT_BYTES)
    rows = []
    for record in records:
        values = list(record.values())
        encoded = list(values)
        for target, sources in SOURCES.items():
            encoded[target] = _compact(values[target], values, sources)
        rows.append(encoded)
    wire = {"version": 2, "coverage": coverage, "fields": list(FIELDS), "records": rows}
    _json_size(wire, MAX_WIRE_BYTES)
    return wire


def _fragments(cell, values, lengths, field, remaining):
    sources = SOURCES.get(field)
    _require(sources is not None and isinstance(cell, list) and 2 <= len(cell) <= 5, "fragment_shape")
    parts, size, position = [], 0, 0
    # Exactly optional-prefix, source1, optional-middle, source2, optional-suffix.
    for source in sources:
        if position < len(cell) and isinstance(cell[position], str):
            literal = cell[position]
            _require(bool(literal), "empty_fragment")
            size += _string_info(literal)[0]; parts.append(literal); position += 1
            _require(size <= remaining, "expanded_limit")
        _require(position < len(cell) and type(cell[position]) is int and cell[position] == source,
                 "fragment_reference")
        _require(source < field and values[source] != "", "fragment_reference")
        size += lengths[source]; parts.append(values[source]); position += 1
        _require(size <= remaining, "expanded_limit")
    if position < len(cell):
        literal = cell[position]
        _require(isinstance(literal, str) and bool(literal), "fragment_literal")
        size += _string_info(literal)[0]; parts.append(literal); position += 1
        _require(size <= remaining, "expanded_limit")
    _require(position == len(cell), "extra_fragment")
    value = "".join(parts)
    return value, size


def decode_wire(wire):
    """Validate strict v2 and return an ordered, unchanged v1 record wrapper.

    Limits count compact JSON UTF-8 without a transport trailing newline and the
    sum of coverage/expanded field UTF-16 units. References never cross rows or
    point forward, nest, normalize, truncate, or authorize additional fields.
    """
    _require(isinstance(wire, dict) and set(wire) == {"version", "coverage", "fields", "records"}, "wire_keys")
    _require(type(wire["version"]) is int and wire["version"] == 2, "wire_version")
    _require(isinstance(wire["fields"], list) and wire["fields"] == list(FIELDS), "wire_fields")
    rows = wire["records"]
    _require(isinstance(rows, list) and len(rows) <= MAX_RECORDS, "record_limit")
    total = _string_info(wire["coverage"])[0]
    _require(total <= MAX_EXPANDED_UTF16_UNITS, "expanded_limit")
    records = []
    for row in rows:
        _require(isinstance(row, list) and len(row) == len(FIELDS), "row_width")
        values, lengths = [], []
        for field, cell in enumerate(row):
            if isinstance(cell, str):
                value, size = cell, _string_info(cell)[0]
            else:
                value, size = _fragments(cell, values, lengths, field,
                                         MAX_EXPANDED_UTF16_UNITS - total)
            total += size
            _require(total <= MAX_EXPANDED_UTF16_UNITS, "expanded_limit")
            values.append(value); lengths.append(size)
        records.append(dict(zip(FIELDS, values)))
    result = {"version": 1, "coverage": wire["coverage"], "records": records}
    _json_size(wire, MAX_WIRE_BYTES)
    _json_size(result, MAX_INPUT_BYTES)
    return result


def _compact_v3(value, previous):
    """Find a smaller exact literal/reference cover with bounded search space."""
    if not value or len(value) > MAX_COMPACTION_CHARACTERS:
        return value
    sources = [(index, text) for index, text in enumerate(previous)
               if text and text in value]
    if not sources:
        return value
    # Literal pieces are (start, end) spans until the chosen path is materialized.
    # No copied growing strings or reference chains are used by this search.
    states = [{} for _ in range(len(value) + 1)]
    states[0][(0, False)] = (0, [])
    count_states = 1
    for position, character in enumerate(value):
        character_bytes = _string_info(character)[1] - 2
        for (count, literal), (cost, pieces) in states[position].items():
            key = (count if literal else count + 1, True)
            if key[0] <= MAX_FRAGMENTS_V3:
                path = (pieces[:-1] + [(pieces[-1][0], position + 1)] if literal
                        else pieces + [(position, position + 1)])
                proposal = (cost + character_bytes + (0 if literal else 3), path)
                destination = states[position + 1]
                if key not in destination or proposal[0] < destination[key][0]:
                    count_states += key not in destination
                    if count_states > MAX_COMPACTION_STATES:
                        return value
                    destination[key] = proposal
            if count >= MAX_FRAGMENTS_V3:
                continue
            for index, text in sources:
                if value.startswith(text, position):
                    end = position + len(text)
                    key = (count + 1, False)
                    proposal = (cost + len(str(index)) + 1, pieces + [index])
                    destination = states[end]
                    if key not in destination or proposal[0] < destination[key][0]:
                        count_states += key not in destination
                        if count_states > MAX_COMPACTION_STATES:
                            return value
                        destination[key] = proposal
    best, best_size = value, _string_info(value)[1]
    for cost, pieces in states[-1].values():
        # Each path cost includes a trailing comma; the array adds one byte net.
        if any(type(part) is int for part in pieces) and cost + 1 < best_size:
            best = [value[part[0]:part[1]] if isinstance(part, tuple) else part
                    for part in pieces]
            best_size = cost + 1
    return best


def encode_records_v3(records, coverage=COVERAGE):
    """Encode the same thirteen strings/order; earlier wire encoders are intact."""
    _records(records, coverage)
    _json_size({"version": 1, "coverage": coverage, "records": records}, MAX_INPUT_BYTES)
    columns = [[] for _ in FIELDS]
    for record in records:
        values = list(record.values())
        for field, value in enumerate(values):
            columns[field].append(_compact_v3(value, values[:field]))
    wire = {"version": 3, "coverage": coverage, "fields": list(FIELDS), "columns": columns}
    _json_size(wire, MAX_WIRE_BYTES)
    return wire


def decode_wire_v3(wire):
    """Validate bounded columns and same-row, strictly backward whole strings."""
    _require(isinstance(wire, dict) and set(wire) == {"version", "coverage", "fields", "columns"}, "wire_keys")
    _require(type(wire["version"]) is int and wire["version"] == 3, "wire_version")
    _require(isinstance(wire["fields"], list) and wire["fields"] == list(FIELDS), "wire_fields")
    columns = wire["columns"]
    _require(isinstance(columns, list) and len(columns) == len(FIELDS), "column_width")
    _require(all(isinstance(column, list) for column in columns), "column_type")
    size = len(columns[0])
    _require(size <= MAX_RECORDS and all(len(column) == size for column in columns), "record_limit")
    total = _string_info(wire["coverage"])[0]
    # Validate the shallow grammar before counting raw JSON. No unbounded nested
    # values are traversed or expanded by the byte counter.
    for field, column in enumerate(columns):
        for cell in column:
            if isinstance(cell, str):
                continue
            _require(isinstance(cell, list) and 1 <= len(cell) <= MAX_FRAGMENTS_V3, "fragment_shape")
            previous_literal, references = False, 0
            for part in cell:
                if isinstance(part, str):
                    _require(bool(part) and not previous_literal, "fragment_literal")
                    previous_literal = True
                else:
                    _require(type(part) is int and 0 <= part < field, "fragment_reference")
                    references += 1
                    previous_literal = False
            _require(references > 0, "fragment_reference")
    _json_size(wire, MAX_WIRE_BYTES)
    records = []
    for row in range(size):
        values, lengths = [], []
        for column in columns:
            cell = column[row]
            if isinstance(cell, str):
                value, units = cell, _string_info(cell)[0]
            else:
                parts, units = [], 0
                for part in cell:
                    if isinstance(part, str):
                        units += _string_info(part)[0]
                        parts.append(part)
                    else:
                        _require(values[part] != "", "fragment_reference")
                        units += lengths[part]
                        parts.append(values[part])
                    _require(units <= MAX_EXPANDED_UTF16_UNITS - total, "expanded_limit")
                value = "".join(parts)
            total += units
            _require(total <= MAX_EXPANDED_UTF16_UNITS, "expanded_limit")
            values.append(value)
            lengths.append(units)
        records.append(dict(zip(FIELDS, values)))
    result = {"version": 1, "coverage": wire["coverage"], "records": records}
    _json_size(result, MAX_INPUT_BYTES)
    return result
