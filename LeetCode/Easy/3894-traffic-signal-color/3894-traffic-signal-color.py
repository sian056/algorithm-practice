class Solution:
    def trafficSignal(self, timer: int) -> str:
        if timer == 0:
            answer = "Green"
        elif timer == 30:
            answer = "Orange"
        elif timer > 30 and timer <= 90:
            answer = "Red"
        else:
            answer = "Invalid"
        
        return answer