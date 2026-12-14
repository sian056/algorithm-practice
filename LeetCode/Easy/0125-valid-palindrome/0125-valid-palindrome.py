class Solution:
    def isPalindrome(self, s: str) -> bool:
        import re
        text = s.lower()
        # 영문, 숫자만 남기기
        cleaned = re.sub(r"[^a-z0-9]", "", text)
        print(cleaned)
        if cleaned[::] == cleaned[::-1]:
            return True
        else:
            return False