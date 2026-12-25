W=$1; export TREE=$W/mut J=2
(umask 077; $S/bin/heavy $W/suite.sh umask077)
(umask 002; $S/bin/heavy $W/suite.sh umask002)
$S/bin/heavy unshare --user --map-user=1000 --map-group=1000 $W/suite.sh nonroot
(unset HOME; $S/bin/heavy $W/suite.sh nohome)
