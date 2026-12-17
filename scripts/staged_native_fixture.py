"""Transport compiled debug fixtures through an unpublished release, never publish it."""
from pathlib import Path
import hashlib, json, os, re, subprocess, sys, tarfile

repo = "radkeangel010-prog/movies47-downloads"
tag = os.environ["RELEASE_TAG"]
name = os.environ["BUNDLE_NAME"]
digest = os.environ["BUNDLE_SHA"]
assert tag == "v1.13.0"
assert re.fullmatch(r"qa-native-tv-1\.13\.0-[a-f0-9]{7}\.tar\.xz", name)
assert re.fullmatch(r"[a-f0-9]{64}", digest)
folder = Path(".qa-native")
runtime = folder / "runtime"
allowed = {
    "android/app/build/outputs/apk/tv/debug/app-tv-debug.apk",
    "android/app/build/outputs/apk/androidTest/tv/debug/app-tv-debug-androidTest.apk",
    "scripts/ci_android_tests.py", "scripts/ci_tv_emulator.py", "scripts/fixture_server.py",
}

def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)

def release():
    data = json.loads(gh("release", "view", tag, "--repo", repo, "--json", "isDraft,assets"))
    assert data["isDraft"], "Temporary fixtures may only be used in an unpublished release"
    return data

if sys.argv[1] == "prepare":
    data = release()
    asset = next(item for item in data["assets"] if item["name"] == name)
    assert asset["digest"] == "sha256:" + digest
    folder.mkdir(exist_ok=True)
    gh("release", "download", tag, "--repo", repo, "--pattern", name, "--dir", str(folder))
    bundle = folder / name
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == digest
    found = set()
    with tarfile.open(bundle) as archive:
        for member in archive:
            assert member.isfile() and member.name in allowed and member.name not in found
            assert member.size < 100 * 1024 * 1024
            path = runtime / member.name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.extractfile(member).read())
            found.add(member.name)
    assert found == allowed
    # These are a matching ephemeral-debug-signed app/test pair. No release-signed
    # instrumentation, application source, customer data or signing keys are used.
    media = runtime / ".tools/sample.mp4"
    media.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=navy:size=320x180:rate=24",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=30", "-t", "30",
                    "-c:v", "libx264", "-threads", "2", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-ac", "2",
                    "-movflags", "+faststart", str(media)], check=True, timeout=120)
    log = runtime / ".tools/fixture.log"
    with log.open("wb") as output:
        subprocess.Popen([sys.executable, str(runtime / "scripts/fixture_server.py")],
                         stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                         start_new_session=True)
    print("Frozen compiled fixtures and synthetic media prepared.", flush=True)
elif sys.argv[1] == "collect":
    release()
    source = runtime / ".tools/ci-results/tv"
    if source.exists():
        output = folder / "qa-native-tv-results-1.13.0.tar.gz"
        with tarfile.open(output, "w:gz") as archive:
            archive.add(source, arcname="tv")
        gh("release", "upload", tag, str(output), "--repo", repo, "--clobber")
        print("Temporary fixture evidence retained for release review; release remains unpublished.")
elif sys.argv[1] == "cleanup":
    data = release()
    asset = next((item for item in data["assets"] if item["name"] == name), None)
    if asset:
        url = asset["apiUrl"]
        assert url.startswith("https://api.github.com/repos/" + repo + "/releases/assets/")
        gh("api", "--method", "DELETE", url)
    print("Temporary compiled input removed; no release was published.")
else:
    raise SystemExit("Expected prepare, collect or cleanup")
