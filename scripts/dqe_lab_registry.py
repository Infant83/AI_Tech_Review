"""Reviewed exercise PDFs and their per-issue Qmod downloads.

The wind pilot retains its own publication ID and assets.
A new ZIP requires independent review before its hash is entered here.
"""

REVIEWED_LABS = {
    "2026-11-14-daily-quantum-exercise": "7b0795b7557972759efa33df216fbbb57379cdbec1cf0edf0804f8c83a4c5e2a",
    "2026-11-16-daily-quantum-exercise": "7ea11fad30a4cceeb7746c7e59885182e04de3a5d7c3c0529ddd91de4e8aebbb",
    "2026-11-17-daily-quantum-exercise-ntca": "4716d5b43bb98627a767768d11fa57c67f9f26a76f3669dafa2b90573a1556fc",
    "2026-11-18-daily-quantum-exercise": "e61af5f3b276b39af1a2cf83c66603070edc0ef547fa9ad04fa1f671b946c1fa",
    "2026-11-20-daily-quantum-exercise": "3da1046e5dc0062ab4baba32e90044f76fe54098c3ef2aff738b0a47232be0ac",
    "2026-11-22-daily-quantum-exercise": "5b3f3bf974fa26a55c7866aa001ff55dfe24ce2a3d24701cb1b0b74e19336728",
    "2026-11-24-daily-quantum-exercise": "865be83f94b39e31d63610c20cb1928feefe945b6c10f9658e52d9f3a01fe864",
    "2026-11-26-daily-quantum-exercise": "b1b114685df110fc91acaafba3bc5873073d472f6eb252b368881708226a9d09",
    "2026-11-28-daily-quantum-exercise": "3afcb327bbcd3816f6183e1cd8923be8e1ee17d8b90b16fe24ed761dae02c84b",
    "2026-11-30-daily-quantum-exercise": "8e4e8761127f2439bc2f0b92995322d45c475aa48e597c563bb7962447a45483",
    "2026-12-02-daily-quantum-exercise": "2e5dcea56c062ed266f6ee7ffdfdf80d29712c7a41bb56a8e371a902d08810bf",
    "2026-12-04-daily-quantum-exercise": "54709b207764ba869481c3e7c29519d1535131e579aaf25ce3065719f8b97adc",
    "2026-12-06-daily-quantum-exercise": "35a75099d9c7bd20082aab4a20f6ef3dbd43b12b063fbfc861f974b634fa1821",
    "2026-12-08-daily-quantum-exercise": "f82f557afc5be3403cb5503949192e2eef0db25e9c3f84b4a1948ea824dd04cf",
    "2026-12-10-daily-quantum-exercise": "531079106667552ef1fcecd9ef29c48105a1e92e3bae77dec7a17695a41f64b4",
    "2026-12-12-daily-quantum-exercise": "220e492264ef9794faf57ec75236ce9f52e89779f0b041f035390c2cbf3341a6",
    "2026-12-14-daily-quantum-exercise": "73691e8f9627bace4258ffe01780683c3f0e96e2492422342d38388d6f33d351",
    "2026-12-16-daily-quantum-exercise": "9ebba26587e4e481e01bb2bf9695490db864fb71e9bea0b68f296e7bd5b15bd4",
    "2026-12-18-daily-quantum-exercise": "9a803ed5e25de78fc34bdbb736249cccbc923bad2a97b7530b131749c1e74551",
    "2026-12-20-daily-quantum-exercise": "1e62849d53ef008ab9aaa71b35dc03a09d7b4d967d7a80554779b40f05839463",
    "2026-12-22-daily-quantum-exercise": "626e463df345c339d7db706f9e41935a4353969a1577c491b849c944166a53f4",
    "2026-12-24-daily-quantum-exercise": "1b63fc8733fe39d9e524b2d5fb10ed18c716797e7af5ba4ac7cb42525bed8d50",
    "2026-12-26-daily-quantum-exercise": "3957a70c4e9e821da3cdb21d49f332f4b27b785a5cb9590bc26061d7f7c543b5"
}

DQE_BUNDLES = {}
DQE_ZIPS = {}
for issue, digest in REVIEWED_LABS.items():
    day = issue[:10]
    lab_id = "2026-12-29-dqe-" + day.replace("-", "") + "-notes-ko"
    href = f"lectures/dqe-{day}/"
    if lab_id in DQE_BUNDLES:
        raise ValueError("Assign a distinct route for a same-day DQE supplement")
    DQE_BUNDLES[lab_id] = {
        "source": f"daily_research_review/dqe-labs/units/{day}/dist",
        "href": href,
        "dqe_issue": issue,
        "files": ("index.html", "en/index.html", "notes.pdf", "resources.zip"),
    }
    DQE_ZIPS[href + "resources.zip"] = digest
