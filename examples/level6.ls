s 0 40 s1
r 30
@ n1 not
r 20
j j1
r 20
@ n2 not
r 20
j j2
r 20
@ n3 not
r 20
j j3
r 90
t t1
s 0 108 s1a
r 110
@ ax or 2
s 0 150 s2
r 30
@ a1 and
s 0 176 s3
# a1 2
$ a1 1
r 120
@ a2 and 2
r 110
t t3
g j1
d 42
j j4
# ax 1
$ ax 1
r 190
t t2
g j2
# a2 1
s 0 220 s4
r 30
@ n5 not
r 80
@ a3 and 2
g j4
# a3 1
$ a3
r 20
d 50
r 60
@ n6 not
r 30
t t5
s 0 280 s5
r 30
@ o8 or
s 0 306 s6
# o8 2
$ o8 1
r 170
u 83
r 30
@ o9 or 2
r 30
t t4
g j3
# o9 1 
