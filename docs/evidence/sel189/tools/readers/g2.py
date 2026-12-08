import subprocess
terms = ["kappa","resume_failed_max","gate_job","off_allowlist_redirect","retry_statuses","crossref","verdict_rule","script-challenge","Just a moment","TEXT_ROUTES","never overwrit","replace_section","kMDItemWhereFroms","names_site","module_global","SIGKILL","promoted","LcshFailed","id.loc.gov","RDSError","kludges.yaml","max_unit_attempts","ceiling_requests","plan_phase2","run_unit"]
for t in terms:
    for repo in ["squiddy","seldon","factory"]:
        r = subprocess.run(["grep","-rIl","--include=*.py","--exclude-dir=.venv","--exclude-dir=.git","--exclude-dir=.claude","-F",t,f"/Users/brock/GitHub/{repo}"],capture_output=True,text=True)
        fs=[f.replace("/Users/brock/GitHub/","") for f in r.stdout.split()]
        fs=[f for f in fs if "/tests/" not in f][:4]
        print(t, repo, len(r.stdout.split()), fs)
