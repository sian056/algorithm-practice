while True:

    l = list(map(int, input().split()))

    if l == [0,0,0]:
        break

    c = max(l)
    l.remove(c)
    
    if c**2 == sum([x**2 for x in l]) :
        print("right")
    else:
        print("wrong")