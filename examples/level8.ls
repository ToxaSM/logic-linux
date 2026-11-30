s 0 40 s1
r 30
@ n1 not
r 50
j j1
r 220
t t1
s 0 100 s2
r 30
@ a1 and
r 20
u 40
r 150
d 30
j j3
r 30
@ a2 or
r 30
t t2
g j1
d 76
r 30
@ o1 and
$ o1 1
# a2 2
g j3
d 70
r 30
@ o4 or
r 50
t t3
s 0 126 s3
# a1 2
s 0 186 s4
r 30
@ n2 not
r 40
j j2
r 20
@ a3 and
g j2
# o1 2
$ a3
# o4 2
s 0 230 s5
r 30
@ o2 or
s 0 256 s6
# o2 2
$ o2
r 20
# a3 2
g j2
d 80
r 40
@ n5 not
r 80
@ n6 not
r 30
t t4
