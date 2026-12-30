class Solution:
    def checkInclusion(self, s1: str, s2: str) -> bool:
        slow = 0
        wind_len = len(s1)

        for fast in range(len(s2)- wind_len + 1):
            window = s2[fast:fast+wind_len]

            if sorted(window) == sorted(s1):
                print(fast)
                return True
        
        return False