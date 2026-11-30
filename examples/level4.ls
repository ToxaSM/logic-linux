s 0 55 s1
r 30
@ o1 or
r 80
@ a1 and
r 80
@ o2 or
r 30
t t1
s 0 81 s2
# o1 2
s 0 130 s3
r 30
@ n1 not 
r 40
j j1
r 40
@ o3 or
g j1
u 35
j j2
# a1 2
g j2
u 55
r 230
t t0
$ o3 1
r 40
j ja
r 40
@ o4 or
r 30
t t2
g ja
# o2 2
s 0 200 s4
r 30
@ a2 and
r 40 
j j3
r 40
@ o5 or
r 40
j j4
# o4 2
g j4
d 40
r 110
t t4
s 0 226 s5
# a2 2
g j3
# o3 2
s 0 300 s6
r 30 
@ o6 or
r 40
j j5
# o5 2
s 0 326 s7
# o6 2
g j5
r 40
@ n2 not
r 95
j j6
u 100
r 55
t t3a
g j6
r 55
t t6