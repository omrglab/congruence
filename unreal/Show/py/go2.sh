#!/bin/bash
# go2.sh SCRATCH NAME < python lines that call mrq("NAME", ...)     waits for the queue to finish, prints files and seconds
cd "$(dirname "$0")"; S=$1; N=$2; bash ue.sh $N 60 > $S/ueout/$N.txt; cut -c1-300 $S/ueout/$N.txt; grep -q "Traceback\|NO ANSWER" $S/ueout/$N.txt && exit 1
for i in $(seq ${WAIT:-100}); do [ -f $S/ueout/$N/DONE ] && break; tail -1 $S/ue.log | grep -q "RequestExit" && { echo CRASH; exit 1; }; sleep .5; done; cat $S/ueout/$N/DONE 2>/dev/null || { echo "not finished"; tail -3 $S/ue.log | cut -c1-220; }; echo; ls -la $S/ueout/$N | head -6
