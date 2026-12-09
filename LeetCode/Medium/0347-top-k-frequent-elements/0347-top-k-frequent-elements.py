class Solution:
    def topKFrequent(self, nums: list[int], k: int) -> list[int]:
        from collections import Counter
        c = Counter(nums)

        answer = sorted(c, key=c.get, reverse=True)[:k]

        return answer