from dataclasses import dataclass, field
from typing import Any, Dict, List
import heapq
import itertools

REMOVED = '<removed-task>'


class Priority():
    def __init__(self, k1, k2):
        self.k1 = k1
        self.k2 = k2
    
    def __le__(self, other):
        return self.k1 < other.k1 or (self.k1 == other.k1 and self.k2 <= other.k2)

    def __lt__(self, other):
        return self.k1 < other.k1 or (self.k1 == other.k1 and self.k2 < other.k2)


class PriorityNode():
    def __init__(self, item, priority):
        self.priority = priority
        self.item = item

    def __le__(self, other):
        return self.priority <= other.priority
    
    def __lt__(self, other):
        return self.priority < other.priority


@dataclass
class PriorityQueue():
    def __init__(self):
        self.pq: List[PriorityNode] = []
        self.entry_finder = {}
        self.counter = itertools.count()

    def top(self):
        return self.pq[0].item
    
    def top_key(self):
        return self.pq[0].priority

    def add_node(self, item, priority: int=0):
        """Add new node to priority queue."""
        if item in self.entry_finder:
            self.remove_node(item)
        count = next(self.counter)
        node = PriorityNode(item, priority)
        entry =[priority, count, node]
        self.entry_finder[item] = entry
        heapq.heappush(self.pq, entry)
        
    def remove_node(self, item):
        """Mark existing item as removed."""
        entry = self.entry_finder.pop(item, None)
        if entry:
            entry[-1] = REMOVED
    
    def pop_node(self):
        """Remove and return the lowest priority node."""
        while self.pq:
            _, _, node = heapq.heappop(self.pq)
            if node is not REMOVED:
                del self.entry_finder[node.item]
                return node.item
        raise KeyError("Pop from an empty priority queue.")

    def update_node_prio(self, item, new_prio):
        """Update priority of an item."""
        if item not in self.entry_finder:
            raise KeyError(f"Item '{item}' not found in priority queue.")
        
        entry = self.entry_finder[item]
        _, _, node = entry
        node.priority = new_prio
        entry[0] = new_prio

        heapq.heapify(self.pq)

    def is_empty(self):
        return len(self.pq) == 0

    def __contains__(self, item: Any):
        return item in self.entry_finder and self.entry_finder[item][-1] != REMOVED

    def __len__(self):
        return len(self.pq)
