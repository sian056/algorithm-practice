class Solution:
    def characterReplacement(self, s: str, k: int) -> int:
        slow = 0
        max_len = 0
        count = {}

        for fast in range(len(s)):
            wind_len = fast - slow + 1
            count[s[fast]] = count.get(s[fast], 0) + 1
            while wind_len - max(count.values()) > k:
                count[s[slow]] = count.get(s[slow]) - 1
                slow += 1
                wind_len -= 1

            if max_len < wind_len:
                max_len = wind_len

        return max_len