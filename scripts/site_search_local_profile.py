"""Read-only source binding for the explicit, opt-in local-byte delivery profile.

This is protocol7, not a new wire format. Publication never prints, minifies or
repairs these outputs. Original7/Worker5/byte5 paths remain separate inputs.
"""
from __future__ import annotations
import hashlib,json
from pathlib import Path

PROFILE = "main-four-binary-local-byte-v1"
PROFILE_MANIFEST_SHA256 = "51bc97cf6a52964a2624f99468b93723792ba0648c0281dd525e8c64a872c41c"
ROOT = Path(__file__).resolve().parents[1]
CONTROLLER = "site-search-v7-local.js"
RUNTIME = "site-search-runtime-v7-local.js"
BINARY = "site-search-binary-v7-local.js"
WORKER = "site-search-lzma-worker-v7-local.js"
BYTE = "site-search-lzma-byte-v7-local.js"
PACKET = "search-records-v7-local.bin"
PUBLIC_ASSETS = (CONTROLLER,RUNTIME,WORKER,BYTE)
OUTPUT_SHA256 = {
    CONTROLLER: "579881c567f7df7473a4bfd6e6726c80bf6577588b71fb8a2be6497ca48bd16f",
    RUNTIME: "8e6ae2a3f2428473d9bd75a826dcf9dd3a3099bbac02ba22d3245c83fe8f3e2e",
    BINARY: "ae91fc9f9fd349ce209023b086d7182bf1da72341b05b47d31713e37a808e09c",
    WORKER: "e6d4a6fcf2264b4c846fe72fabafa211b99ee24aeceff3ab0d8d42aec3e707ca",
    BYTE: "65d249ad45ed4f57782ab4b71cb4fb025bc3de8ac7e6430267a487a53b3d30df",
}
SNAPSHOT = "publication/search-compatibility/v7-fe9fef64.bin"
V7_REVISION = "fe9fef64cfc012bc08b71064c22dd32b9500a89f"
V7_SHA256 = "627df0c1c681c975a18603dd0173f930e125fc29fcddfae3b874f955b154d720"
V7_METADATA = {"revision":V7_REVISION,"sha256":V7_SHA256,"bytes":84611,"records":259,
    "raw_bytes":308219,"raw_sha256":"c6267ccb9665a4b1b35ee7b91f9db62a7110cd75cb7cd4d2dcd3cb6702e2c99c",
    "freshness":"cutover snapshot; reload current page for latest active7 local profile"}
LEGACY_ASSET_SHA256 = {
    "site-search-v7.js":"9c83120e42cb7d4c8d1c42de9dd1ee5008cc9d6e6ef1e035971eb9baf00c1b62",
    "site-search-runtime-v7.js":"83b0dc9b04e08d1f268d922f38ac07087d5ea1b98a20c8da59c97d56b7e10863",
    "site-search-lzma-worker-v5.js":"8181100f76b77b57389fa2f18d245423b83f3907127408ef7d1cfb91abc69690",
    "site-search-lzma-byte-v5.js":"b1098880a9791f4e1826667d9a18bc2959391bc6e76920e1fa9510a28a4d29ee",
}

def _need(value,message):
    if not value:raise ValueError("Local search profile: "+message)

def _sha(raw):return hashlib.sha256(raw).hexdigest()

def typed_equal(left,right):
    if type(left) is not type(right):return False
    if type(left) is dict:return set(left)==set(right) and all(typed_equal(left[key],right[key]) for key in left)
    if type(left) is list:return len(left)==len(right) and all(typed_equal(a,b) for a,b in zip(left,right))
    return left==right

def _read(root,relative,limit=1024*1024):
    root=Path(root);relative_path=Path(relative)
    _need(not root.is_symlink() and not relative_path.is_absolute() and ".." not in relative_path.parts,"invalid source path")
    path=root/relative_path
    _need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()),"nonregular source: "+relative)
    for parent in path.parents:
        if parent==root:break
        _need(not parent.is_symlink(),"symlink source parent")
    _need(path.stat().st_size<=limit,"source limit")
    with path.open("rb") as stream:raw=stream.read(limit+1)
    _need(len(raw)<=limit,"growing source limit")
    return raw

def _pinned(root,pin):
    _need(type(pin) is dict and set(pin)=={"path","bytes","sha256"},"pin schema")
    raw=_read(root,pin["path"])
    _need(type(pin["bytes"]) is int and len(raw)==pin["bytes"] and _sha(raw)==pin["sha256"],"source/output pin differs: "+pin["path"])
    return raw

def _unique(items):
    value={}
    for key,item in items:
        _need(key not in value,"duplicate provenance key");value[key]=item
    return value

def profile_assets(repo_root=ROOT):
    """Return independently expected bytes after strict read-only derivation."""
    try:
        from .build_search_runtime_v7 import apply_edits,build_bundle_bytes,validate_bundle
    except ImportError:
        from build_search_runtime_v7 import apply_edits,build_bundle_bytes,validate_bundle
    root=Path(repo_root)
    for name,digest in LEGACY_ASSET_SHA256.items():
        _need(_sha(_read(root,"scripts/public_assets/"+name))==digest,"original7 closure pin: "+name)
    raw_record=_read(root,"scripts/search-local-profile-v1.json")
    _need(_sha(raw_record)==PROFILE_MANIFEST_SHA256,"closed manifest SHA")
    record=json.loads(raw_record,object_pairs_hook=_unique)
    _need(set(record)=={"version","profile","protocol","status","source_pairs","printing","byte","runtime"},"manifest keys")
    _need(type(record["version"]) is int and record["version"]==1 and record["profile"]==PROFILE
          and type(record["protocol"]) is int and record["protocol"]==7
          and record["status"]=="OPT_IN_SOURCE_CANDIDATE_NOT_ACTIVE_DEFAULT","profile selection")
    printing=record["printing"]
    _need(typed_equal(printing,{"tool":"Terser","version":"5.44.1","parser":"Acorn 8.19.0","compress":False,"mangle":False,
        "comments":"@license|@preserve","postprocess":"Arrow and ternary token-offset spaces, matching the existing printer.",
        "proof_sha256":"bdae399c84bd5d5a24aad742974132aabafacf275f5ea5d1ec3511217bb7699c"}),"printing provenance")
    wanted_changes={
        CONTROLLER:[['assets/search-records-v7.bin','assets/search-records-v7-local.bin'],['site-search-runtime-v7.js','site-search-runtime-v7-local.js'],['form.dataset.searchFormat !== "7" ||','form.dataset.searchFormat !== "7" || form.dataset.searchRuntimeProfile !== "main-four-binary-local-byte-v1" ||']],
        BINARY:[['assets/site-search-lzma-worker-v5.js','assets/site-search-lzma-worker-v7-local.js']],
        WORKER:[['site-search-lzma-byte-v5.js','site-search-lzma-byte-v7-local.js']],
    }
    _need(type(record["source_pairs"]) is list and len(record["source_pairs"])==3,"source pair count")
    files={}
    for row in record["source_pairs"]:
        _need(type(row) is dict and set(row)=={"original","source","output","literal_changes","printing_AST_equivalent"},"source pair keys")
        name=Path(row["output"]["path"]).name
        _need(name in wanted_changes and name not in files and row["output"]["path"]=="scripts/public_assets/"+name
              and row["source"]["path"]==row["output"]["path"].replace(".js",".source.js")
              and row["literal_changes"]==wanted_changes[name] and row["printing_AST_equivalent"] is True,"source pair identity")
        expected=_pinned(root,row["original"])
        original_name={CONTROLLER:"site-search-v7.source.js",BINARY:"site-search-binary-v7.source.js",WORKER:"site-search-lzma-worker-v5.source.js"}[name]
        _need(row["original"]["path"]=="scripts/public_assets/"+original_name,"original source identity")
        for before,after in wanted_changes[name]:
            before,after=before.encode(),after.encode();_need(expected.count(before)==1,"literal occurrence")
            expected=expected.replace(before,after,1)
        _need(_pinned(root,row["source"])==expected,"readable source recipe")
        files[name]=_pinned(root,row["output"])
    byte=record["byte"]
    _need(set(byte)=={"source","input","generated_output","license","provenance","recipe","binding_AST_proof"},"byte provenance keys")
    for key,name in {"source":"site-search-lzma-byte-v5.source.js","input":"site-search-lzma-byte-v5.js","license":"lzma-js-LICENSE.txt","provenance":"lzma-js-provenance.json"}.items():
        _need(byte[key]["path"]=="scripts/public_assets/"+name,"byte input path");_pinned(root,byte[key])
    _need(byte["input"]["sha256"]=="b1098880a9791f4e1826667d9a18bc2959391bc6e76920e1fa9510a28a4d29ee","original byte5 input")
    proof=byte["binding_AST_proof"]
    _need(typed_equal(proof,{"profile":"acorn-lexical-bindings-v1","input_AST_sha256":"6ec8efca085491ac3d925d243f1b6c160f3d42b821a20ddb7069654ae9ffb8ab","output_AST_sha256":"6ec8efca085491ac3d925d243f1b6c160f3d42b821a20ddb7069654ae9ffb8ab","bindings":236,"scopes":219,"public_names_properties_literals_guards_and_license_preserved":True,"Terser":"5.44.1","compress":False,"mangle":{"toplevel":False,"properties":False},"keep_fnames":True,"keep_classnames":True}),"byte binding proof")
    files[BYTE]=apply_edits(_pinned(root,byte["input"]),byte["recipe"])
    _need(typed_equal(byte["generated_output"], {"path":"assets/"+BYTE,"bytes":14051,"sha256":OUTPUT_SHA256[BYTE]}),"generated byte descriptor")
    _need(len(files[BYTE])==14051 and _sha(files[BYTE])==OUTPUT_SHA256[BYTE],"derived byte output")
    runtime=record["runtime"]
    _need(set(runtime)=={"input","input_manifest","output","before","after","occurrences","component_relation"},"runtime provenance keys")
    _need(runtime["input"]["path"]=="scripts/public_assets/site-search-runtime-v7.js"
          and runtime["input_manifest"]["path"]=="scripts/search-runtime-bundle-v7.json"
          and runtime["output"]["path"]=="scripts/public_assets/"+RUNTIME
          and runtime["input"]["sha256"]=="83b0dc9b04e08d1f268d922f38ac07087d5ea1b98a20c8da59c97d56b7e10863"
          and runtime["before"]=="assets/site-search-lzma-worker-v5.js" and runtime["after"]=="assets/site-search-lzma-worker-v7-local.js"
          and type(runtime["occurrences"]) is int and runtime["occurrences"]==1
          and runtime["component_relation"]=="Original independently source-bound optimized Binary7 member plus the same one Worker literal change as the readable local Binary7. Historical member markers describe original input, not derived output offsets.","runtime input/literal")
    _pinned(root,runtime["input_manifest"])
    _need(not validate_bundle(root),"original runtime source/member binding")
    original=build_bundle_bytes(root)
    _need(original==_pinned(root,runtime["input"]),"original runtime output")
    before,after=runtime["before"].encode(),runtime["after"].encode();_need(original.count(before)==1,"runtime literal count")
    files[RUNTIME]=original.replace(before,after,1)
    _need(files[RUNTIME]==_pinned(root,runtime["output"]),"derived runtime output")
    _need(set(files)==set(OUTPUT_SHA256),"derived file set")
    for name,raw in files.items():_need(_sha(raw)==OUTPUT_SHA256[name],"closed output hash: "+name)
    return files

def frozen_v7_raw(repo_root=ROOT):
    """Exact cutover bytes; complete native restoration is a reader check."""
    try:
        from .site_search_binary import _header_and_tail
    except ImportError:
        from site_search_binary import _header_and_tail
    raw=_read(repo_root,SNAPSHOT)
    _need(len(raw)==V7_METADATA["bytes"] and _sha(raw)==V7_SHA256,"frozen7 packet pin")
    header,_tail=_header_and_tail(raw)
    _need(header["bytes"]==V7_METADATA["raw_bytes"] and header["sha256"]==V7_METADATA["raw_sha256"],"frozen7 raw pin")
    return raw
