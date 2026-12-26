class Solution:
    def toggleLightBulbs(self, bulbs: list[int]) -> list[int]:
        from collections import Counter

        count_bulbs = Counter(bulbs)
        on_bulbs = []

        for c in count_bulbs:
            if count_bulbs[c] % 2 != 0:
                on_bulbs.append(c)

        return sorted(on_bulbs)