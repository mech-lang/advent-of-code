from pathlib import Path
import audit_cases,sys
audit_cases.BUILD='ad1c0e50b725d7c261848bbdd67e4bb45cd13a6ab40aedd811d0a3cc01cf8fea'
audit_cases.run(*(Path(d).resolve() for d in sys.argv[1:]))
