"""The flyers of the bank with the lowest push limits without observers and rods."""
import glob, count
rows = [(*count.count(p), p) for p in glob.glob('flyers/**/*.flyer', recursive=True)]
for what, bad in (('no observer, no rod', ('observer', 'rod')), ('no observer', ('observer',))):
    print(what); [print(pl, k, p) for pl, k, p in sorted((r for r in rows if not any(b in r[1] for b in bad)), key=lambda r: r[0])[:12]]
