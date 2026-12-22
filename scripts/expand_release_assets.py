"""Expand frozen signed APKs in an existing draft; never publish or edit a feed."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,os,re,subprocess,tarfile,tempfile
assert os.environ.get('GITHUB_ACTIONS')=='true'
repo=os.environ['GITHUB_REPOSITORY'];assert repo=='radkeangel010-prog/movies47-downloads'
tag=os.environ['INPUT_TAG'];name=os.environ['INPUT_BUNDLE'];digest=os.environ['INPUT_SHA256']
assert re.fullmatch(r'v\d+\.\d+\.\d+',tag) and re.fullmatch(r'signed-assets-[a-f0-9]{7}\.tar\.xz',name) and re.fullmatch(r'[a-f0-9]{64}',digest)
def gh(*args):return subprocess.check_output(['gh',*map(str,args)],text=True)
def release():
 value=json.loads(gh('release','view',tag,'--repo',repo,'--json','isDraft,assets'));assert value['isDraft'];return value
data=release();packed=next(a for a in data['assets'] if a['name']==name);assert packed['digest']=='sha256:'+digest
expected={f'movies47-{edition}{suffix}.apk' for edition in ('mobile','tv') for suffix in ('','-armeabi-v7a','-arm64-v8a','-x86','-x86_64')}
expected|={'INSTALLATION.md','SHA256SUMS.txt','ffmpeg-audio-source-'+tag[1:]+'.tar.xz'}
with tempfile.TemporaryDirectory() as temporary:
 folder=Path(temporary);gh('release','download',tag,'--repo',repo,'--pattern',name,'--dir',folder)
 assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest
 with tarfile.open(folder/name) as archive:
  members=archive.getmembers();assert 1<=len(members)<=14 and len({m.name for m in members})==len(members) and 'manifest.json' in {m.name for m in members} and {m.name for m in members}<=expected|{'manifest.json'}
  assert all(m.isfile() and 0<m.size<200*1024*1024 for m in members) and sum(m.size for m in members)<400*1024*1024
  manifest=json.load(archive.extractfile('manifest.json'));assert set(manifest)==expected
  for member in members:
   if member.name=='manifest.json':continue
   payload=archive.extractfile(member).read();assert len(payload)==manifest[member.name]['bytes'] and hashlib.sha256(payload).hexdigest()==manifest[member.name]['sha256']
   (folder/member.name).write_bytes(payload)
 def upload(asset):
  old=next((a for a in data['assets'] if a['name']==asset),None)
  if old:assert old['state']=='uploaded' and old['size']==manifest[asset]['bytes'] and old['digest']=='sha256:'+manifest[asset]['sha256']
  else:
   assert (folder/asset).is_file(),'A missing draft asset must be supplied in the frozen transport'
   gh('release','upload',tag,folder/asset,'--repo',repo)
  print('Verified draft asset '+asset,flush=True)
 with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(upload,sorted(expected)))
 after=release();assert {a['name'] for a in after['assets']}==expected|{name}
 for asset in after['assets']:
  if asset['name']!=name:assert asset['state']=='uploaded' and asset['digest']=='sha256:'+manifest[asset['name']]['sha256'] and asset['size']==manifest[asset['name']]['bytes']
 asset_url=packed['apiUrl'];assert re.fullmatch(r'https://api.github.com/repos/'+re.escape(repo)+r'/releases/assets/[0-9]+',asset_url)
 gh('api','--method','DELETE',asset_url)
 assert {a['name'] for a in release()['assets']}==expected
print('All thirteen exact files verified; compressed transport removed. Release remains a draft; updater feed unchanged.')
