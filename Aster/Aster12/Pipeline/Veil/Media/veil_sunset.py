"""A second film with identical pose and water tracks in sunset light."""
import sys,json
from pathlib import Path
import veil_show as show
from veil_tracks import read,wet,need,alignment

root=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
show.TAKE,show.MOVIE='FilmSunset','Sunset'
pair=[read(root/show.TAKE/m/'track.csv') for m in (show.ONE,show.TWO)]
data={mode:wet(rows,i) for i,(mode,rows) in enumerate(zip((show.ONE,show.TWO),pair),1)}
data['alignment']=alignment(*pair,'sunset')
for mode,rows in zip((show.ONE,show.TWO),pair):
    base=read(root/'Film'/mode/'track.csv')
    need(all(r['scene']=='Sunset' for r in rows),'wrong light')
    for k in ['frame','immersion','impact','trail','film','water_z']:
        need([r[k] for r in base]==[r[k] for r in rows],'cannot share the '+k+' curve')
show.save(show.two_up(root,show.POSTER),dest/'Sunset.jpg')
show.encode(root,dest)
show.verify(root,dest)
(dest/'SunsetTracks.json').write_text(json.dumps(data,indent=2),'utf8')
print('VEIL_SUNSET_OK',data['alignment'])
