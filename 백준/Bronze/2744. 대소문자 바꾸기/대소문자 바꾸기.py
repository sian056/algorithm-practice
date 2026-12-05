string = input()

for s in string:
    if s.isupper():
        print(s.lower(), end='')
    elif s.islower():
        print(s.upper(), end='')