W='/Users/brock/GitHub/seldon/.claude/worktrees/idempotent-sparking-pizza/docs/evidence/sel189/work/ctai_tests_reading.md'
parts=[open('/tmp/sel189/'+p).read() for p in ('job2.md','job3_head.md','job3_summary.md','job3_tail.md','job3_tables.md')]
open(W,'w',encoding='utf-8').write('\n'.join(x.rstrip('\n')+'\n' for x in parts))
print(sum(1 for _ in open(W)))
