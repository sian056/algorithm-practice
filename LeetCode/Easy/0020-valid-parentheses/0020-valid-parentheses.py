class Solution:
    def isValid(self, s: str) -> bool:
        stack = []
        pair = {'(':')', '{':'}', '[':']'}
        answer = True

        for b in s:
            if b in pair:
                stack.append(b)
            else:
                if stack and pair[stack[-1]] == b:
                    stack.pop()
                else:
                    answer = False
                    break
  
        if stack:
            answer = False
        
        return answer
