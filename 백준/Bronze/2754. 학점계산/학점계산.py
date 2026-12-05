score = input()

alph = score[0]

if alph == "A":
    grade = 4
elif alph == "B":
    grade = 3
elif alph == "C":
    grade = 2
elif alph == "D":
    grade = 1
elif alph == "F":
    answer = 0.0

if len(score) >=2:
    check = score[1]
    if check == "+":
        plus = 0.3
    elif check == "0":
        plus = 0.0
    elif check == "-":
        plus = -0.3

    answer = grade + plus

print(answer)
