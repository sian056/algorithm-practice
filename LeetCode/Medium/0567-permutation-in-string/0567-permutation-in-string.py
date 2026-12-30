class Solution:
    def checkInclusion(self, s1: str, s2: str) -> bool:
        from collections import Counter

        count_s1 = Counter(s1)

        slow = 0
        K = len(s1)
        wind = {}

        for fast in range(len(s2)):
            wind[s2[fast]] = wind.get(s2[fast], 0) + 1

            if fast-slow >= K :
                if wind.get(s2[slow]) <= 1:
                    wind.pop(s2[slow])
                else:
                    wind[s2[slow]] = wind[s2[slow]] - 1
                slow += 1

            if wind == count_s1:
                return True

        
        return False