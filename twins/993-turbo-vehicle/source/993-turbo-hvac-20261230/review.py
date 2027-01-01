"""Make a portable, offline view of the sampled surfaces, assembly and load cases."""
from twin import HERE, TITLE, COLOURS, assemblies, guide, scan, np, json
from PIL import Image
import io, base64
def build():
    data=np.load(HERE/'rays.npz')
    # Hillshade is only a map. Missing cells stay blank in the section data.
    upper=data['donor_upper']
    gy,gx=np.gradient(upper/5)
    shade=np.clip(145+np.nan_to_num(40*gx-55*gy),60,232)
    shade=np.where(np.isnan(upper),30,shade)
    buf=io.BytesIO()
    Image.fromarray(shade[::-1].astype('uint8')).save(buf,format='PNG')
    def heights(a):return np.nan_to_num(a,nan=-999).round(1).tolist()
    def rows(name):return scan.read(HERE/(name+'.csv'))
    payload=dict(map=base64.b64encode(buf.getvalue()).decode(),tops=heights(data['outer_skin']),
        bottom=heights(upper),layouts=assemblies(),labels=TITLE,colors=COLOURS,
        traces=[r for r in rows('performance_transient') if r['capacity_J_K']=='100000'],
        route=[p.tolist() for p in guide()],power=json.loads((HERE/'performance.json').read_text()),
        fit=rows('revision')+[r for r in rows('layout') if r['system'].startswith('E_Duo')],
        wheel=rows('wheel_detail'))
    (HERE/'index.html').write_text((HERE/'review.in').read_text().replace('DATA_HERE',json.dumps(payload,separators=(',',':'))))
if __name__=='__main__':build()
