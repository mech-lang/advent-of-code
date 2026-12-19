from pathlib import Path
import audit_cases,sys
audit_cases.BUILD='fa4a2333d346b035ee4a627231f13ef2c074fb6e2205bfc711c380294381ea36'
audit_cases.run(*(Path(d).resolve() for d in sys.argv[1:]))
