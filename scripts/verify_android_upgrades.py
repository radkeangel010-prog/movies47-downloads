"""Install frozen release APKs over empty, offline fixtures; no app source needed."""
from pathlib import Path
import hashlib, json, os, re, subprocess, sys, time, uuid
import xml.etree.ElementTree as ET

REPO = "radkeangel010-prog/movies47-downloads"
PACKAGE = "com.movies47.app"
edition = os.environ["EDITION"]
tag = os.environ["RELEASE_TAG"]
assert edition in ("mobile", "tv") and re.fullmatch(r"v1\.13\.0", tag)
expected = os.environ[edition.upper() + "_SHA"]
assert re.fullmatch(r"[a-f0-9]{64}", expected)
folder = Path(".qa-upgrade") / edition
evidence = folder / "evidence"
evidence.mkdir(parents=True, exist_ok=True)
previous = {
    "1.11.5": {"mobile": "f372836ff8b3ebe03f9afc7f8e83fda8f6c72624957aa2ff7aa10dc40289aada", "tv": "184d021577b46eb115ea2fbc39bb3d635bec64724ddb602793d7e5968113956f"},
    "1.12.0": {"mobile": "e3e8c74178b6817e72bda055e0d29173515c86e18a883f07f32d80f29a6fab77", "tv": "2f3aff25f0f15dad12adcd5d7f81dc569baa5edd1b8be25a437e37f68a6a285c"},
}

def call(*args, check=True):
    result = subprocess.run(args, capture_output=True, timeout=120)
    if check and result.returncode:
        raise RuntimeError("Command failed: " + args[0] + " " + result.stderr.decode(errors="replace")[:400])
    return result.stdout

def adb(*args, **options):
    return call("adb", *args, **options)

def apk(version):
    return folder / version / ("movies47-" + edition + ".apk")

def download():
    release = json.loads(call("gh", "release", "view", tag, "--repo", REPO, "--json", "isDraft,assets"))
    assert release["isDraft"], "This workflow checks an unpublished release"
    item = next(v for v in release["assets"] if v["name"] == "movies47-" + edition + ".apk")
    assert item["digest"] == "sha256:" + expected
    versions = {**{v: values[edition] for v, values in previous.items()}, tag[1:]: expected}
    for version, digest in versions.items():
        target = apk(version)
        target.parent.mkdir(parents=True, exist_ok=True)
        call("gh", "release", "download", "v" + version, "--repo", REPO, "--pattern", target.name, "--dir", str(target.parent))
        assert hashlib.sha256(target.read_bytes()).hexdigest() == digest
    print("Frozen APKs and both previous release checksums verified.", flush=True)

def test():
    adb("root"); adb("wait-for-device")
    assert adb("shell", "id", "-u").strip() == b"0"
    adb("shell", "wm", "size", "1280x720" if edition == "tv" else "400x860")
    adb("shell", "wm", "density", "213" if edition == "tv" else "160")
    adb("shell", "settings", "put", "secure", "immersive_mode_confirmations", "confirmed")
    if adb("shell", "pm", "path", "com.android.launcher3", check=False).strip():
        adb("shell", "am", "force-stop", "com.android.launcher3", check=False)
        adb("shell", "pm", "disable-user", "--user", "0", "com.android.launcher3", check=False)
    # The emulator stays offline, including Ethernet and IPv6. No panel requests.
    adb("shell", "iptables", "-I", "OUTPUT", "!", "-o", "lo", "-j", "REJECT")
    adb("shell", "ip6tables", "-I", "OUTPUT", "!", "-o", "lo", "-j", "REJECT")
    adb("shell", "cmd", "connectivity", "airplane-mode", "enable")
    settings = "/data/user/0/" + PACKAGE + "/shared_prefs/settings.xml"
    results = []
    for version in previous:
        adb("shell", "am", "force-stop", PACKAGE)
        adb("uninstall", PACKAGE, check=False)
        adb("install", str(apk(version)))
        adb("shell", "am", "start", "-W", "-n", PACKAGE + "/.MainActivity")
        doc = identity = None
        for _ in range(60):
            try:
                doc = ET.fromstring(adb("exec-out", "cat", settings, check=False))
                identity = doc.find("string[@name='installation_id']")
                if version == "1.12.0" or identity is not None and identity.text:
                    break
            except ET.ParseError:
                pass
            time.sleep(1)
        assert doc is not None, "Baseline settings did not open"
        # 1.12 defers identity creation offline; seed the persisted activated field.
        seeded = version == "1.12.0" and (identity is None or not identity.text)
        if seeded:
            if identity is None:
                identity = ET.SubElement(doc, "string", {"name": "installation_id"})
            identity.text = str(uuid.uuid4())
        assert identity is not None and identity.text
        identifier = identity.text
        adb("shell", "am", "force-stop", PACKAGE)
        code = doc.find("string[@name='pair_code']")
        if code is None:
            code = ET.SubElement(doc, "string", {"name": "pair_code"})
        code.text = "TEST5"
        seed = folder / "settings.xml"
        seed.write_bytes(ET.tostring(doc, encoding="utf-8", xml_declaration=True))
        adb("push", str(seed), "/data/local/tmp/m47-upgrade-settings.xml")
        adb("shell", "cp", "/data/local/tmp/m47-upgrade-settings.xml", settings)
        adb("shell", "rm", "-f", settings + ".bak")
        adb("install", "-r", str(apk(tag[1:])))
        adb("shell", "am", "start", "-W", "-n", PACKAGE + "/.MainActivity")
        ui = ""
        for _ in range(15):
            adb("shell", "uiautomator", "dump", "/sdcard/upgrade-ui.xml", check=False)
            ui = adb("exec-out", "cat", "/sdcard/upgrade-ui.xml", check=False).decode(errors="replace")
            if "TEST5" in ui:
                break
            time.sleep(1)
        after = ET.fromstring(adb("exec-out", "cat", settings))
        assert after.find("string[@name='installation_id']").text == identifier
        assert after.find("string[@name='pair_code']").text == "TEST5"
        assert "TEST5" in ui and "Live TV" not in ui
        package = adb("shell", "dumpsys", "package", PACKAGE).decode(errors="replace")
        assert "versionCode=30" in package and "versionName=1.13.0" in package
        proof = {"from": version, "to": tag[1:], "edition": edition, "sha256": expected,
                 "identityPreserved": True, "activationCodePreserved": True, "activationGateVerified": True,
                 "baselineIdentitySeededOffline": seeded, "providerRequestsBlocked": True}
        (evidence / (version + ".json")).write_text(json.dumps(proof, indent=2) + "\n")
        (evidence / (version + ".png")).write_bytes(adb("exec-out", "screencap", "-p"))
        print("UPGRADE_RESULT " + json.dumps(proof), flush=True)
        results.append(proof)
    print("All signed upgrade checks passed: " + edition, flush=True)

if sys.argv[1] == "download":
    download()
elif sys.argv[1] == "test":
    try:
        test()
    finally:
        (evidence / "logcat.txt").write_bytes(adb("logcat", "-d", check=False))
        (evidence / "current.png").write_bytes(adb("exec-out", "screencap", "-p", check=False))
else:
    raise SystemExit("Expected download or test")
