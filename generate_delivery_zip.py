import os
import zipfile

root = os.getcwd()
zipname = os.path.join(root, 'netadmin_api_entrega.zip')
include_files = ['README.md', 'requirements.txt', '.env.example', 'inventario.db', 'Reporte_Fase13_NetAdmin_API.docx']
dirs = ['app', 'data', 'reportes', 'tests']

# remove existing zip
if os.path.exists(zipname):
    try:
        os.remove(zipname)
    except Exception as e:
        print('REMOVE_OLD_ZIP_FAILED', e)

added = 0
skipped = 0
with zipfile.ZipFile(zipname, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
    for f in include_files:
        if os.path.exists(f):
            try:
                zf.write(f, arcname=os.path.basename(f))
                print('ADD', f)
                added += 1
            except Exception as e:
                print('SKIP', f, e)
                skipped += 1
    for d in dirs:
        if os.path.exists(d):
            for dirpath, _, filenames in os.walk(d):
                for fname in filenames:
                    full = os.path.join(dirpath, fname)
                    rel = os.path.relpath(full, root)
                    try:
                        zf.write(full, arcname=rel)
                        print('ADD', rel)
                        added += 1
                    except Exception as e:
                        print('SKIP', rel, e)
                        skipped += 1

print('RESULT', 'added=%d' % added, 'skipped=%d' % skipped)
print('ZIP_OK' if os.path.exists(zipname) else 'ZIP_FAIL')
