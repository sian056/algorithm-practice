def solution(files):
    answer = []
    file_list = []
    
    for file in files:
        HEAD = ""
        NUMBER = ""
        state = "HEAD"
        
        for f in file:
            if state == "HEAD":
                if f.isdigit():
                    state = "NUMBER"
                    NUMBER +=f
                else:
                    HEAD += f
                    
            elif state == "NUMBER":
                if f.isdigit():
                    NUMBER += f
                else:
                    break
                
        file_list.append((HEAD.lower(), int(NUMBER), file))
        
    sorted_list = sorted(file_list, key=lambda x: (x[0], x[1]))
    
    print(sorted_list)
    
    for l in sorted_list:
        answer.append(l[-1])
    
    return answer