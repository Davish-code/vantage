import importlib, sys
mods=["numpy","pandas","scipy","sklearn","xgboost","geopandas","shapely","pyproj","h3","osmnx","networkx","rapidfuzz","ortools","fastapi","uvicorn","sqlalchemy","psycopg","pydantic","requests","pytest"]
bad=0
print("Python",sys.version.split()[0])
for m in mods:
    try: importlib.import_module(m); print("OK  ",m)
    except Exception as e: bad+=1; print("FAIL",m,"->",e)
print("\nAll good" if not bad else f"\n{bad} problem(s): fix before continuing")
