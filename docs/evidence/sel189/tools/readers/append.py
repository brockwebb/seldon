import re
out = '/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/docs/evidence/sel189/work/hazbrief_reading.md'
body = open('/tmp/sel189/job2.md', encoding='utf-8').read()
# drop the trailing all-files table (already stated above)
body = body.split('\n#### All ten files')[0].rstrip() + '\n'
with open(out, 'a', encoding='utf-8') as fh:
    fh.write(body)
print('appended', body.count('\n'), 'lines')
