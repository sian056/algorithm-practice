class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        anagram_dict = {}

        for s in strs:
            key = tuple(sorted(s))
            group = anagram_dict.get(key, [])
            group.append(s)
            
            anagram_dict[key] = group
        

        return list(anagram_dict.values())