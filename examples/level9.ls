s 0 40 s0
r 30
@ n0 not
r 150
j j0
r 120
t t1
g j0
d 47
r 20
@ o2 or
r 60
t t2
s 0 100 s1
r 30
@ n1 not
r 50
j j1
r 40
@ a1 and
r 10
# o2 2
g j1
d 60
r 140
j j5
r 80
t t3
s 0 140 s2
r 30
@ a2 and
r 20
j j2
# a1 2
s 0 166 s3
# a2 2
s 0 235 s4
r 30
@ n2 not
r 20
j j3
r 20
@ a3 and 2
g j2
# a3 1
$ a3
r 40
@ a4 and
r 20
j j6
r 35
@ o3 or 2
r 30
t t4
s 0 300 s5
r 30
@ o1 or
s 0 326 s6
# o1 2
$ o1
r 20
j j7
r 20
@ a5 or 2
r 20
# a4 2
g j7
d 30
r 100
u 20
r 20
@ o5 or 2
r 20
u 15
r 15
@ o4 or 2
r 20
t t5
g j3
# a5 1
g j5
# o3 1
g j6
d 35
j j8
# o4 1
g j8
l 60
# o5 1

