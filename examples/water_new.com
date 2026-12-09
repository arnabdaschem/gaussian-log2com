%chk=water.chk
%mem=2GB
%nprocshared=4
# opt freq b3lyp/6-31g(d) guess=read

Water: continue from the last geometry

0 1
O       0.00000000     0.00000000     0.11730000
H       0.00000000     0.75720000    -0.46920000
H       0.00000000    -0.75720000    -0.46920000

