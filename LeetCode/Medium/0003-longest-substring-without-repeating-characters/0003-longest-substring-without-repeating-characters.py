class Solution:
    def lengthOfLongestSubstring(self, s: str) -> int:
        slow = 0
        max_len = 0

        substr = set()

        for fast in range(len(s)):
            while s[fast] in substr:
                substr.discard(s[slow])
                slow += 1

            substr.add(s[fast])

            if max_len < len(substr):
                max_len = len(substr)

        return max_len
