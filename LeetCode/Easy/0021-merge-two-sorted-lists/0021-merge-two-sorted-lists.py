# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def mergeTwoLists(self, list1: ListNode | None, list2: ListNode | None) -> ListNode | None:
        dummy = ListNode()
        tail = dummy

        curr1 = list1
        curr2 = list2

        while curr1 and curr2:
            if curr1.val <= curr2.val:
                tail.next = curr1
                tail = curr1
                curr1 = curr1.next
            else:
                tail.next = curr2
                tail = curr2
                curr2 = curr2.next
        
        # 남은 노드를 tail 뒤에 붙이기
        if curr1:
            tail.next = curr1
        else:
            tail.next = curr2

        return dummy.next

"""
        while list1_idx < len(list1) and list2_idx < len(list2):
            if list1.val <= list2[list2_idx]:
                list1.next = curr2
                list1_idx+=1
            else:
                list2.next = list1[list1_idx]
                list2_idx
"""