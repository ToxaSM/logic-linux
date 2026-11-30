s 0 45 s1
r 30 
@ n1 not
r 270
t t0
s 0 100 s1a
r 30
@ n1a not
r 110
@ a1 and
r 120
t t1
s 0 150 s2
r 30
@ a2 and
r 40
j j1
r 106
@ a3 and
r 85 
t t2
g j1
# a1 2
s 0 176 s3
# a2 2
s 0 231 s4
r 30
@ n2 not
r 80
j j2
r 190
t t3
g j2
# a3 2
s 0 280 s5
r 30
@ o1 or
r 78 
@ n3 not
r 78
@ n4 not
r 35
t t4
s 0 306 s6
# o1 2