"""
Normalize product_code values in silverpos.stocks.

This script will:
 - read every document in the `stocks` collection
 - compute normalized = str(product_code or code).strip().upper()
 - if normalized differs from current stored value, update the document setting
   product_code = normalized and also set a `_product_code_orig` field with the original

Run from the workspace root with your Python interpreter. It will print a summary and
NOT remove data.

Usage (PowerShell):
    python .\op\normalize_product_codes.py

Make a backup before running if you are unsure.
"""
from pymongo import MongoClient


def normalize_value(v):
    if v is None:
        return None
    try:
        s = str(v)
    except Exception:
        return None
    return s.strip().upper()


def main():
    client = MongoClient('mongodb://localhost:27017/')
    db = client['silverpos']
    col = db['stocks']

    total = 0
    updated = 0
    print('Scanning stocks collection...')
    for doc in col.find({}):
        total += 1
        orig_pc = doc.get('product_code')
        alt_code = doc.get('code')
        source = orig_pc if orig_pc is not None else alt_code
        norm = normalize_value(source)
        if not norm:
            print(f"Skipping _id={doc.get('_id')}: no code-like field")
            continue
        # if product_code already normalized and equal, skip
        if isinstance(orig_pc, str) and orig_pc.strip().upper() == norm:
            continue
        # perform update: set product_code and keep _product_code_orig
        try:
            col.update_one({'_id': doc.get('_id')}, {'$set': {'product_code': norm}, '$setOnInsert': {}})
            # record original if not present
            if '_product_code_orig' not in doc:
                col.update_one({'_id': doc.get('_id')}, {'$set': {'_product_code_orig': orig_pc}})
            updated += 1
            print(f"Updated _id={doc.get('_id')}: product_code -> {norm!r} (orig={orig_pc!r}, alt_code={alt_code!r})")
        except Exception as e:
            print(f"Error updating _id={doc.get('_id')}: {e}")

    print(f"Done. Scanned {total} docs, updated {updated} docs.")


if __name__ == '__main__':
    main()
