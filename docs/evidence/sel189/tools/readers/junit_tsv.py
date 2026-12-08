import xml.etree.ElementTree as ET
with open('/tmp/sel189/junit_per_test.tsv', 'w') as out:
    out.write('file\ttest\tseconds_sq141_contended\n')
    for tc in ET.parse('/Users/brock/.cache/squiddy/sq141/full_plain/junit.xml').iter('testcase'):
        f = 'tests/' + tc.get('classname').split('tests.', 1)[1].replace('.', '/') + '.py'
        out.write(f"{f}\t{tc.get('name')}\t{tc.get('time')}\n")
