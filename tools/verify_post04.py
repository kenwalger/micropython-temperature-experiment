"""Reconcile the saved Post 04 captures against the Post 03 reference image.

Host only; no hardware access, no source evidence writes. The reference codec
and scanner are reused; reconstructed bytes are not new physical captures.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from firmware.journal.codec import encode_diagnostic, encode_observation
from firmware.journal.layout import COMMITTED, SLOT_SIZE, slot_address
from firmware.journal.record import encode_record
from tools.verify_fram_recovery import Image
from tools.fram_recovery_probe import recovery_report

JID = bytes.fromhex("8c2ec099120c4d7c881d83b56ad0b7e3")
BASELINE = "d8898ad916ef16f83f74943ef342aaea5a7f8074bfa149d731be3026eed0325e"
RECOVERED = "18b7f7fe818c1aebfe573c657925fc151e2708a8f450501cde9509bf31e6cde8"
FINAL = "a5f018f1af6e115009c19b34b4720a97eaacded8394ca4472d221102fa7a6bee"
OBSERVATION = {
    "read_at_utc": "2026-12-15T16:28:01Z",
    "timestamp_basis": "rtc_after_conversion",
    "rtc_osf": False,
    "sensor_rom": "287eeed100000063",
    "temperature_c": 15.625,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def lines(path):
    raw = path.read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return raw.decode(encoding).strip().splitlines()


def recovery_capture(path):
    data = lines(path)
    require(len(data) == 3 and data[0] == "REC_BEGIN"
            and data[2] == "REC_END" and data[1].startswith("REC_RESULT "),
            f"{path.name}: recovery framing")
    return json.loads(data[1].split(" ", 1)[1])


def replace_empty(image, sequence, kind, payload):
    address = slot_address(sequence - 1)
    require(image[address:address + SLOT_SIZE] == b"\xff" * SLOT_SIZE,
            f"sequence {sequence}: slot not empty")
    return (image[:address] + encode_record(JID, sequence, kind, payload, COMMITTED)
            + image[address + SLOT_SIZE:])


def verify(reference, evidence):
    original = reference.read_bytes()
    require(len(original) == 32768 and sha(original) == BASELINE, "3D baseline mismatch")
    recovered = original
    for sequence in (4, 5):
        recovered = replace_empty(recovered, sequence, 2, encode_diagnostic(None))
    final = replace_empty(recovered, 6, 1, encode_observation(OBSERVATION))
    require(sha(recovered) == RECOVERED and sha(final) == FINAL, "reconstructed hash mismatch")

    reports = {}
    for filename, image, count in (
        ("baseline-recovery.txt", original, 3),
        ("post-interruption-recovery-01.txt", recovered, 5),
        ("pre-continuation-recovery.txt", recovered, 5),
        ("final-recovery.txt", final, 6),
    ):
        expected = recovery_report(Image(image))
        require(expected["journal_id"] == JID.hex() and not expected["errors"]
                and expected["counts"] == dict(EMPTY=488-count, PENDING=0,
                    COMMITTED_VALID=count, COMMITTED_INVALID=0, UNKNOWN=0, UNREADABLE=0)
                and (expected["frontier"], expected["next_sequence"], expected["next_slot"])
                == (count-1, count+1, count), f"{filename}: reference state")
        require(recovery_capture(evidence / filename) == expected, f"{filename}: capture mismatch")
        reports[filename] = expected

    work = lines(evidence / "power-interruption-01.txt")
    events = [(s.split(" ", 1)[0], json.loads(s.split(" ", 1)[1]))
              for s in work if s.startswith(("WORK_ATTEMPT ", "WORK_COMMIT "))]
    require(events == [(tag, {"sequence": n, "slot": n-1})
                       for tag, n in (("WORK_ATTEMPT", 4), ("WORK_COMMIT", 4),
                                      ("WORK_ATTEMPT", 5), ("WORK_COMMIT", 5),
                                      ("WORK_ATTEMPT", 6))], "workload event mismatch")
    require(any("ClearCommError failed" in line for line in work)
            and not any(s.startswith(("WORK_END", "WORK_STOP")) for s in work),
            "workload termination evidence mismatch")

    cont = lines(evidence / "continuation-01.txt")
    require(len(cont) == 7 and cont[0].startswith("HOST_UTC_BEFORE ")
            and cont[1] == "CONT_BEGIN" and cont[5] == "CONT_END"
            and cont[6].startswith("HOST_UTC_AFTER "), "continuation framing")
    expected_events = (
        ("CONT_ACQ", dict(attempts=1, status="ACCEPTED", failures=[], observation=OBSERVATION)),
        ("CONT_ATTEMPT", dict(sequence=6, slot=5)),
        ("CONT_PASS", dict(sequence=6, slot=5, committed=6, empty=482,
                           next_sequence=7, next_slot=6, observation=OBSERVATION)),
    )
    for line, (tag, result) in zip(cont[2:5], expected_events):
        require(line.startswith(tag + " ") and json.loads(line.split(" ", 1)[1]) == result,
                f"{tag}: continuation mismatch")

    return {
        "pass": True,
        "scope": "Saved capture reconciliation; host reconstruction, not a new FRAM read",
        "journal_id": JID.hex(),
        "baseline_sha256": BASELINE,
        "reconstructed_post_interruption_sha256": RECOVERED,
        "reconstructed_final_sha256": FINAL,
        "matched_device_reports": reports,
        "protected_and_descriptor_preserved": True,
        "post_interruption_changed_slots": [3, 4],
        "continuation_changed_slots": [5],
        "input_sha256": {reference.name: sha(original), **{
            name: sha((evidence / name).read_bytes())
            for name in (*reports, "power-interruption-01.txt", "continuation-01.txt")
        }},
        "limitations": [
            "Host encoder and scanner are shared with the device reference implementation.",
            "Full-image fingerprint comparison is not an independent physical recapture.",
            "An announced append and empty target do not establish a mid-write cut.",
            "Sensor and RTC diagnoses are documented separately; not validated by this verifier.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path,
                        default=ROOT / "evidence/experiment-3d/verified/read.bin")
    parser.add_argument("--evidence", type=Path, default=ROOT / "evidence/experiment-3f")
    args = parser.parse_args()
    print(json.dumps(verify(args.reference, args.evidence), indent=2))


if __name__ == "__main__":
    main()
