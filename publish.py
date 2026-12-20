"""Prepare the static edition for GitHub Pages from the EJS export."""
from pathlib import Path
import re, shutil

app = Path('frameworks/posculo')
site = Path('docs')
site.mkdir(exist_ok=True)
for path in [app/'public/css',app/'public/js',Path('sources/images')]:
    shutil.copytree(path,site/path.name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.*'))
for f in (app/'offline').glob('*.html'):
    html = f.read_text().replace('../public/','').replace('../../../sources/images/','images/')
    (site/f.name).write_text(html)
for page in site.glob('*.html'):
    for path in re.findall(r'(?:src|href)="([^"]+)"',page.read_text()):
        if not path.startswith(('https:', '#', 'data:')):
            assert (site/path).is_file(), (page,path)
