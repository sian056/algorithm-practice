def solution(citations):
    
    sorted_citations = sorted(citations)
    max_len = len(citations)
    for i in range(max_len):
        h = max_len - i
        if sorted_citations[i] >= h:
            return h
        
        
    return 0