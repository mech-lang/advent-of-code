from pathlib import Path
import audit_cases,sys
audit_cases.BUILD='8ec891452b7dd1e3e34c23fe5efb4db5abcac8b6895a4d6f530534200a82142a'
audit_cases.run(*(Path(d).resolve() for d in sys.argv[1:]))
