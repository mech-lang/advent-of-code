from pathlib import Path
import audit_cases,sys
audit_cases.BUILD='e466d48505503658933ec9cdccc7e5d4240a3dd0eee619dd32149c62d0d2b317'
audit_cases.run(*(Path(d).resolve() for d in sys.argv[1:]))
