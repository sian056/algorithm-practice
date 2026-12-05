all_list = set(range(1,31))
submit_list = []
for i in range(28):
    submit_list.append(int(input()))


a, b = list(all_list - set(submit_list))

print(a if a < b else b)
print(b if a < b else a)