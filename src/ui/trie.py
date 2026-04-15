"""Trie data structure for fast prefix-based experiment search."""


class TrieNode:
    """Node in the trie."""
    def __init__(self):
        self.children = {}
        self.is_end = False


class Trie:
    """Trie for O(m) prefix search where m = length of prefix."""

    def __init__(self):
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        """Insert a word into the trie."""
        node = self.root
        for char in word:
            if char not in node.children:
                node.children[char] = TrieNode()
            node = node.children[char]
        node.is_end = True

    def search_prefix(self, prefix: str) -> list[str]:
        """Return all words in trie with given prefix, sorted."""
        if not prefix:
            return self._collect_all(self.root)

        node = self.root
        for char in prefix:
            if char not in node.children:
                return []
            node = node.children[char]

        # Collect all words from this node
        return [prefix + suffix for suffix in self._collect_all(node)]

    def _collect_all(self, node: TrieNode, prefix: str = "") -> list[str]:
        """DFS to collect all words from a node."""
        results = []
        if node.is_end:
            results.append(prefix)
        for char, child in sorted(node.children.items()):
            results.extend(self._collect_all(child, prefix + char))
        return results
