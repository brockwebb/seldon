#!/usr/bin/perl
# SEL-183 profile instrument: log each git invocation's wall time to $SEL183_PROC_LOG, then return git's exit code.
use strict; use warnings; use Time::HiRes qw(time);
my $t0 = time();
my $rc = system('/usr/bin/git', @ARGV);
my $t1 = time();
my $code = $rc == -1 ? 127 : ($rc & 127 ? 128 + ($rc & 127) : $rc >> 8);
if (my $log = $ENV{SEL183_PROC_LOG}) {
  my $sub = join(' ', map { my $a = $_; $a =~ s/["\\\n]/ /g; substr($a, 0, 60) } @ARGV[0 .. ($#ARGV < 3 ? $#ARGV : 3)]);
  if (open(my $f, '>>', $log)) {
    printf $f "{\"kind\": \"git\", \"pid\": %d, \"ppid\": %d, \"t0\": %.6f, \"t1\": %.6f, \"argv\": \"%s\"}\n",
      $$, getppid(), $t0, $t1, $sub;
    close $f;
  }
}
exit $code;
