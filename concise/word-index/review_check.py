from pathlib import Path
import audit_cases,sys
audit_cases.BUILD='97563b4233cf4c50c44e286ba852d7534cd7a2c18d7e9bdb879ed574f612562c'
audit_cases.run(*(Path(d).resolve() for d in sys.argv[1:]))
