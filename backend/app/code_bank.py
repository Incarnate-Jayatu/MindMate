"""Write-the-function questions. Each has hidden tests, a hint and a reference solution.

tests are (setup statements, expression to print, expected output). tools/verify_answers.py runs every
reference solution through the real grader, so a wrong test cannot slip in.
"""
from .models import CodeQuestion

ARR_PRE = 'string arrStr(int a[], int n) { string s; for (int i = 0; i < n; i++) { if (i) s += " "; s += to_string(a[i]); } return s; }'

LL_PRE = (
    "struct Node { int v; Node* next; };\n"
    "Node* build(vector<int> xs) { Node* h = nullptr; Node* t = nullptr; for (int x : xs) { Node* n = new Node{x, nullptr}; if (!h) h = n; else t->next = n; t = n; } return h; }\n"
    'string str(Node* h) { string s; for (Node* p = h; p; p = p->next) { if (!s.empty()) s += " "; s += to_string(p->v); } return s; }'
)

DLL_PRE = (
    "struct DNode { int v; DNode* prev; DNode* next; };\n"
    "DNode* buildD(vector<int> xs) { DNode* h = nullptr; DNode* t = nullptr; for (int x : xs) { DNode* n = new DNode{x, t, nullptr}; if (!h) h = n; else t->next = n; t = n; } return h; }\n"
    "DNode* tailOf(DNode* h) { while (h && h->next) h = h->next; return h; }\n"
    'string strFwd(DNode* h) { string s; for (DNode* p = h; p; p = p->next) { if (!s.empty()) s += " "; s += to_string(p->v); } return s; }\n'
    'string strBack(DNode* t) { string s; for (DNode* p = t; p; p = p->prev) { if (!s.empty()) s += " "; s += to_string(p->v); } return s; }'
)

BST_PRE = (
    "struct T { int v; T* l; T* r; };\n"
    "T* ins(T* t, int x) { if (!t) return new T{x, nullptr, nullptr}; if (x < t->v) t->l = ins(t->l, x); else t->r = ins(t->r, x); return t; }\n"
    "T* buildT(vector<int> xs) { T* r = nullptr; for (int x : xs) r = ins(r, x); return r; }\n"
    'string inStr(T* t) { if (!t) return ""; string s = inStr(t->l); if (!s.empty()) s += " "; s += to_string(t->v); string b = inStr(t->r); if (!b.empty()) s += " " + b; return s; }'
)

def _starter(signature, ret="0"):
    return f"{signature} {{\n    // your code here\n    return {ret};\n}}" if ret is not None else f"{signature} {{\n    // your code here\n}}"

def _q(concept, difficulty, title, prompt, starter, tests, solution, hint, prelude="", must_recurse=None):
    return dict(concept_id=concept, difficulty=difficulty, title=title, prompt=prompt, starter=starter, tests=[list(t) for t in tests],
                solution=solution, hint=hint, prelude=prelude, must_recurse=must_recurse)

def _sort_tests(fn, cases):
    return [(f"int a[] = {{{', '.join(map(str, c))}}}; {fn}(a, {len(c)});", f"arrStr(a, {len(c)})", " ".join(map(str, sorted(c)))) for c in cases]

CODE_QUESTIONS = [
    # ---------------- arrays ----------------
    _q("arrays", 2, "Largest element",
       "Write maxElement(a, n) that returns the largest value among the first n elements of the array. n is at least 1.",
       _starter("int maxElement(int a[], int n)"),
       [("int a[] = {3, 9, 2};", "maxElement(a, 3)", "9"), ("int a[] = {-5, -2, -9};", "maxElement(a, 3)", "-2"),
        ("int a[] = {7};", "maxElement(a, 1)", "7"), ("int a[] = {1, 5, 5, 2, 4};", "maxElement(a, 5)", "5"),
        ("int a[] = {10, 20, 30, 40};", "maxElement(a, 2)", "20")],
       "int maxElement(int a[], int n) {\n    int best = a[0];\n    for (int i = 1; i < n; i++)\n        if (a[i] > best) best = a[i];\n    return best;\n}",
       "Start with the first element as your best so far, then compare it with every other element."),
    _q("arrays", 3, "Second largest",
       "Write secondLargest(a, n) that returns the second largest distinct value. The array always has at least two different values.",
       _starter("int secondLargest(int a[], int n)"),
       [("int a[] = {5, 1, 9, 9, 3};", "secondLargest(a, 5)", "5"), ("int a[] = {2, 8};", "secondLargest(a, 2)", "2"),
        ("int a[] = {4, 4, 7, 7, 1};", "secondLargest(a, 5)", "4"), ("int a[] = {-1, -5, -3};", "secondLargest(a, 3)", "-3"),
        ("int a[] = {10, 9, 8, 7};", "secondLargest(a, 4)", "9")],
       "int secondLargest(int a[], int n) {\n    int first = a[0], second = INT_MIN;\n    for (int i = 1; i < n; i++) {\n        if (a[i] > first) { second = first; first = a[i]; }\n        else if (a[i] < first && a[i] > second) second = a[i];\n    }\n    return second;\n}",
       "Keep two variables, the largest and second largest so far. A repeated largest value must not count as the second."),
    # ---------------- loops ----------------
    _q("loops", 2, "Sum of digits",
       "Write sumDigits(n) that returns the sum of the digits of n (n is 0 or more). For example sumDigits(123) is 6.",
       _starter("int sumDigits(int n)"),
       [("", "sumDigits(123)", "6"), ("", "sumDigits(0)", "0"), ("", "sumDigits(9999)", "36"), ("", "sumDigits(100)", "1"), ("", "sumDigits(7)", "7")],
       "int sumDigits(int n) {\n    int s = 0;\n    while (n > 0) {\n        s += n % 10;\n        n /= 10;\n    }\n    return s;\n}",
       "n % 10 is the last digit and n / 10 removes it. Repeat while n is above 0."),
    _q("loops", 3, "Count divisors",
       "Write countDivisors(n) that returns how many positive numbers divide n exactly (n is at least 1). For example 6 has 4 divisors: 1, 2, 3 and 6.",
       _starter("int countDivisors(int n)"),
       [("", "countDivisors(1)", "1"), ("", "countDivisors(6)", "4"), ("", "countDivisors(12)", "6"), ("", "countDivisors(13)", "2"), ("", "countDivisors(36)", "9")],
       "int countDivisors(int n) {\n    int c = 0;\n    for (int i = 1; i <= n; i++)\n        if (n % i == 0) c++;\n    return c;\n}",
       "Try every number from 1 up to n and count the ones where n % i == 0."),
    # ---------------- recursion ----------------
    _q("recursion", 2, "Power",
       "Write power(base, exp) using recursion. It returns base raised to exp (exp is 0 or more). For example power(2, 10) is 1024.",
       _starter("int power(int base, int exp)"),
       [("", "power(2, 10)", "1024"), ("", "power(5, 0)", "1"), ("", "power(3, 1)", "3"), ("", "power(7, 3)", "343"), ("", "power(10, 4)", "10000")],
       "int power(int base, int exp) {\n    if (exp == 0) return 1;\n    return base * power(base, exp - 1);\n}",
       "Base case: anything to the power 0 is 1. Otherwise base * power(base, exp - 1).", must_recurse="power"),
    _q("recursion", 3, "Greatest common divisor",
       "Write gcd(a, b) using recursion (Euclid's method). It returns the greatest common divisor of two numbers that are 0 or more.",
       _starter("int gcd(int a, int b)"),
       [("", "gcd(12, 18)", "6"), ("", "gcd(17, 5)", "1"), ("", "gcd(100, 10)", "10"), ("", "gcd(0, 5)", "5"), ("", "gcd(48, 36)", "12")],
       "int gcd(int a, int b) {\n    if (b == 0) return a;\n    return gcd(b, a % b);\n}",
       "gcd(a, b) is the same as gcd(b, a % b). It stops when b is 0, and the answer is a.", must_recurse="gcd"),
    # ---------------- strings ----------------
    _q("strings", 2, "Palindrome check",
       "Write isPalindrome(s) that returns true if the string reads the same forwards and backwards. The empty string counts as a palindrome.",
       _starter("bool isPalindrome(string s)", "false"),
       [("", 'isPalindrome("level")', "true"), ("", 'isPalindrome("abca")', "false"), ("", 'isPalindrome("")', "true"),
        ("", 'isPalindrome("a")', "true"), ("", 'isPalindrome("noon")', "true"), ("", 'isPalindrome("ab")', "false")],
       "bool isPalindrome(string s) {\n    int i = 0, j = (int)s.size() - 1;\n    while (i < j) {\n        if (s[i] != s[j]) return false;\n        i++;\n        j--;\n    }\n    return true;\n}",
       "Compare the first and last characters, then move both inwards."),
    _q("strings", 3, "Count vowels",
       "Write countVowels(s) that counts the letters a, e, i, o and u in the string, uppercase or lowercase.",
       _starter("int countVowels(string s)"),
       [("", 'countVowels("hello")', "2"), ("", 'countVowels("rhythm")', "0"), ("", 'countVowels("AEIOU")', "5"),
        ("", 'countVowels("Programming")', "3"), ("", 'countVowels("")', "0")],
       "int countVowels(string s) {\n    int c = 0;\n    for (char ch : s) {\n        ch = tolower(ch);\n        if (ch == 'a' || ch == 'e' || ch == 'i' || ch == 'o' || ch == 'u') c++;\n    }\n    return c;\n}",
       "Loop over the characters. tolower(ch) lets you check one lowercase letter instead of ten."),
    # ---------------- stacks ----------------
    _q("stacks", 2, "Balanced parentheses",
       "Write balanced(s) for a string made only of ( and ). Return true if every ( has a matching ) in the right order.",
       _starter("bool balanced(string s)", "false"),
       [("", 'balanced("()")', "true"), ("", 'balanced("(())()")', "true"), ("", 'balanced("(()")', "false"),
        ("", 'balanced(")(")', "false"), ("", 'balanced("")', "true"), ("", 'balanced("())")', "false")],
       "bool balanced(string s) {\n    stack<char> st;\n    for (char c : s) {\n        if (c == '(') st.push(c);\n        else {\n            if (st.empty()) return false;\n            st.pop();\n        }\n    }\n    return st.empty();\n}",
       "Push on (, pop on ). Popping from an empty stack means the string is not balanced."),
    _q("stacks", 3, "Postfix evaluation",
       "Write evalPostfix(s) for an expression in postfix form: numbers and the operators + - * separated by single spaces. For example \"2 3 4 * +\" is 14.",
       _starter("int evalPostfix(string s)"),
       [("", 'evalPostfix("2 3 +")', "5"), ("", 'evalPostfix("5 1 2 + 4 * + 3 -")', "14"), ("", 'evalPostfix("9 3 -")', "6"),
        ("", 'evalPostfix("7")', "7"), ("", 'evalPostfix("2 3 4 * +")', "14"), ("", 'evalPostfix("10 20 *")', "200")],
       "int evalPostfix(string s) {\n    stack<int> st;\n    istringstream in(s);\n    string tok;\n    while (in >> tok) {\n        if (tok == \"+\" || tok == \"-\" || tok == \"*\") {\n            int b = st.top(); st.pop();\n            int a = st.top(); st.pop();\n            if (tok == \"+\") st.push(a + b);\n            else if (tok == \"-\") st.push(a - b);\n            else st.push(a * b);\n        } else st.push(stoi(tok));\n    }\n    return st.top();\n}",
       "Push numbers. On an operator, pop two numbers (the second popped is the left side), apply it and push the result."),
    # ---------------- queues ----------------
    _q("queues", 2, "Sum of the first k",
       "Write sumFirstK(q, k) that returns the sum of the first k elements of the queue. k is never more than the size of the queue. The queue is passed by value, so you may pop from it.",
       _starter("int sumFirstK(queue<int> q, int k)"),
       [("queue<int> q; for (int x : {4, 5, 6, 7}) q.push(x);", "sumFirstK(q, 3)", "15"),
        ("queue<int> q; for (int x : {4, 5, 6, 7}) q.push(x);", "sumFirstK(q, 0)", "0"),
        ("queue<int> q; for (int x : {4, 5, 6, 7}) q.push(x);", "sumFirstK(q, 4)", "22"),
        ("queue<int> q; q.push(9);", "sumFirstK(q, 1)", "9"), ("queue<int> q; for (int x : {1, 2, 3}) q.push(x);", "sumFirstK(q, 2)", "3")],
       "int sumFirstK(queue<int> q, int k) {\n    int s = 0;\n    for (int i = 0; i < k; i++) {\n        s += q.front();\n        q.pop();\n    }\n    return s;\n}",
       "front() reads the next element and pop() removes it. Do both k times."),
    _q("queues", 3, "Last survivor",
       "People numbered 1 to n stand in a circle. Starting from 1, every k-th person leaves, until one is left. Write lastSurvivor(n, k) using a queue. For example lastSurvivor(5, 2) is 3.",
       _starter("int lastSurvivor(int n, int k)"),
       [("", "lastSurvivor(5, 2)", "3"), ("", "lastSurvivor(7, 3)", "4"), ("", "lastSurvivor(1, 1)", "1"),
        ("", "lastSurvivor(4, 1)", "4"), ("", "lastSurvivor(6, 2)", "5"), ("", "lastSurvivor(10, 3)", "4")],
       "int lastSurvivor(int n, int k) {\n    queue<int> q;\n    for (int i = 1; i <= n; i++) q.push(i);\n    while (q.size() > 1) {\n        for (int i = 1; i < k; i++) {\n            q.push(q.front());\n            q.pop();\n        }\n        q.pop();\n    }\n    return q.front();\n}",
       "Move the first k-1 people to the back of the queue, then remove the next one. Repeat until one is left."),
    # ---------------- linked lists ----------------
    _q("linkedlist", 2, "Length of a list",
       "Write length(head) that returns the number of nodes in a singly linked list. The empty list (head is nullptr) has length 0.",
       _starter("int length(Node* head)"),
       [("", "length(build({1, 2, 3}))", "3"), ("", "length(build({}))", "0"), ("", "length(build({7}))", "1"),
        ("", "length(build({4, 4, 4, 4, 4}))", "5")],
       "int length(Node* head) {\n    int n = 0;\n    for (Node* p = head; p != nullptr; p = p->next) n++;\n    return n;\n}",
       "Walk with a pointer: p = p->next until p becomes nullptr, counting each step.", prelude=LL_PRE),
    _q("linkedlist", 3, "Reverse a list",
       "Write reverseList(head) that reverses a singly linked list and returns the new head. Change the next pointers, do not build a new list.",
       _starter("Node* reverseList(Node* head)", "head"),
       [("", "str(reverseList(build({1, 2, 3})))", "3 2 1"), ("", "str(reverseList(build({})))", ""), ("", "str(reverseList(build({5})))", "5"),
        ("", "str(reverseList(build({1, 2})))", "2 1"), ("", "str(reverseList(build({4, 3, 2, 1})))", "1 2 3 4")],
       "Node* reverseList(Node* head) {\n    Node* prev = nullptr;\n    while (head != nullptr) {\n        Node* nxt = head->next;\n        head->next = prev;\n        prev = head;\n        head = nxt;\n    }\n    return prev;\n}",
       "Keep prev and the current node. Save current->next before you overwrite it, or you lose the rest of the list.", prelude=LL_PRE),
    # ---------------- doubly linked lists ----------------
    _q("dll", 2, "Find the tail",
       "Write getTail(head) that returns the last node of a doubly linked list. The list is never empty.",
       _starter("DNode* getTail(DNode* head)", "head"),
       [("", "getTail(buildD({1, 2, 3}))->v", "3"), ("", "getTail(buildD({9}))->v", "9"),
        ("", "strBack(getTail(buildD({1, 2, 3})))", "3 2 1"), ("", "getTail(buildD({4, 5}))->v", "5")],
       "DNode* getTail(DNode* head) {\n    while (head->next != nullptr) head = head->next;\n    return head;\n}",
       "Keep moving with head = head->next until the next pointer is nullptr.", prelude=DLL_PRE),
    _q("dll", 3, "Remove the first node",
       "Write removeFirst(head) that removes the first node of a doubly linked list and returns the new head (nullptr if the list becomes empty). The new head's prev must be nullptr.",
       _starter("DNode* removeFirst(DNode* head)", "head"),
       [("", "strFwd(removeFirst(buildD({1, 2, 3})))", "2 3"), ("", "removeFirst(buildD({1, 2, 3}))->prev == nullptr", "true"),
        ("", "removeFirst(buildD({9})) == nullptr", "true"), ("", "strBack(tailOf(removeFirst(buildD({1, 2, 3, 4}))))", "4 3 2")],
       "DNode* removeFirst(DNode* head) {\n    DNode* newHead = head->next;\n    if (newHead != nullptr) newHead->prev = nullptr;\n    return newHead;\n}",
       "The second node becomes the head. Do not forget that its prev pointer still points at the removed node.", prelude=DLL_PRE),
    # ---------------- binary search trees ----------------
    _q("bst", 2, "Insert into a BST",
       "Write insertNode(root, x) that inserts x into a binary search tree (smaller values go left, others go right) and returns the root. Inserting into an empty tree (nullptr) creates a new node. Nodes are T { int v; T* l; T* r; }.",
       _starter("T* insertNode(T* root, int x)", "root"),
       [("", "inStr(insertNode(insertNode(insertNode(nullptr, 5), 3), 8))", "3 5 8"), ("", "inStr(insertNode(nullptr, 4))", "4"),
        ("", "inStr(insertNode(buildT({5, 2}), 9))", "2 5 9"), ("", "inStr(insertNode(buildT({5, 2, 9}), 1))", "1 2 5 9"),
        ("", "insertNode(buildT({5}), 3)->l->v", "3")],
       "T* insertNode(T* root, int x) {\n    if (root == nullptr) return new T{x, nullptr, nullptr};\n    if (x < root->v) root->l = insertNode(root->l, x);\n    else root->r = insertNode(root->r, x);\n    return root;\n}",
       "Recursion: an empty spot is where the new node goes; otherwise go left or right and reconnect the result.", prelude=BST_PRE),
    _q("bst", 3, "Height of a tree",
       "Write height(root) that returns the number of nodes on the longest path from the root down to a leaf. An empty tree has height 0. Nodes are T { int v; T* l; T* r; }.",
       _starter("int height(T* root)"),
       [("", "height(nullptr)", "0"), ("", "height(buildT({5}))", "1"), ("", "height(buildT({5, 3, 8, 1}))", "3"),
        ("", "height(buildT({1, 2, 3, 4}))", "4"), ("", "height(buildT({4, 2, 6, 1, 3, 5, 7}))", "3")],
       "int height(T* root) {\n    if (root == nullptr) return 0;\n    return 1 + max(height(root->l), height(root->r));\n}",
       "The height is 1 plus the taller of the two subtrees. An empty tree is the base case.", prelude=BST_PRE),
    # ---------------- searching ----------------
    _q("searching", 2, "Linear search",
       "Write linearSearch(a, n, target) that returns the index of the first element equal to target, or -1 if it is not there.",
       _starter("int linearSearch(int a[], int n, int target)", "-1"),
       [("int a[] = {4, 9, 7, 2};", "linearSearch(a, 4, 7)", "2"), ("int a[] = {4, 9, 7, 2};", "linearSearch(a, 4, 5)", "-1"),
        ("int a[] = {3, 3, 3};", "linearSearch(a, 3, 3)", "0"), ("int a[] = {8};", "linearSearch(a, 1, 8)", "0"),
        ("int a[] = {1, 2, 3, 4, 5};", "linearSearch(a, 5, 5)", "4")],
       "int linearSearch(int a[], int n, int target) {\n    for (int i = 0; i < n; i++)\n        if (a[i] == target) return i;\n    return -1;\n}",
       "Check the elements one by one and return the index as soon as you find a match."),
    _q("searching", 3, "Binary search",
       "Write binarySearch(a, n, target) for an array sorted in increasing order with no repeats. Return the index of target, or -1 if it is missing. Halve the range each step.",
       _starter("int binarySearch(int a[], int n, int target)", "-1"),
       [("int a[] = {1, 3, 5, 7, 9, 11};", "binarySearch(a, 6, 7)", "3"), ("int a[] = {1, 3, 5, 7, 9, 11};", "binarySearch(a, 6, 1)", "0"),
        ("int a[] = {1, 3, 5, 7, 9, 11};", "binarySearch(a, 6, 11)", "5"), ("int a[] = {1, 3, 5, 7, 9, 11};", "binarySearch(a, 6, 4)", "-1"),
        ("int a[] = {5};", "binarySearch(a, 1, 5)", "0"), ("int a[] = {2, 4, 6, 8};", "binarySearch(a, 4, 9)", "-1")],
       "int binarySearch(int a[], int n, int target) {\n    int lo = 0, hi = n - 1;\n    while (lo <= hi) {\n        int mid = (lo + hi) / 2;\n        if (a[mid] == target) return mid;\n        if (a[mid] < target) lo = mid + 1;\n        else hi = mid - 1;\n    }\n    return -1;\n}",
       "Look at the middle element. If it is too small, search the right half, otherwise the left half."),
    # ---------------- sorting ----------------
    _q("sorting", 2, "Bubble sort",
       "Write bubbleSort(a, n) that sorts the first n elements of the array in increasing order, in place.",
       _starter("void bubbleSort(int a[], int n)", None),
       _sort_tests("bubbleSort", [[4, 2, 5, 1], [3, 1, 2], [1, 2, 3], [5, 4, 3, 2, 1], [2, 2, 1], [9]]),
       "void bubbleSort(int a[], int n) {\n    for (int i = 0; i < n - 1; i++)\n        for (int j = 0; j < n - 1 - i; j++)\n            if (a[j] > a[j + 1]) swap(a[j], a[j + 1]);\n}",
       "Repeatedly compare neighbours a[j] and a[j+1] and swap them if they are in the wrong order.", prelude=ARR_PRE),
    _q("sorting", 3, "Selection sort",
       "Write selectionSort(a, n) that sorts the first n elements in increasing order, in place, by repeatedly moving the smallest remaining element to the front.",
       _starter("void selectionSort(int a[], int n)", None),
       _sort_tests("selectionSort", [[64, 25, 12, 22, 11], [3, 3, 1], [1], [2, 1], [7, 5, 6, 4]]),
       "void selectionSort(int a[], int n) {\n    for (int i = 0; i < n - 1; i++) {\n        int m = i;\n        for (int j = i + 1; j < n; j++)\n            if (a[j] < a[m]) m = j;\n        swap(a[i], a[m]);\n    }\n}",
       "For each position i, find the index of the smallest value from i to the end and swap it into place.", prelude=ARR_PRE),
    # ---------------- bit manipulation ----------------
    _q("bits", 2, "Count set bits",
       "Write countSetBits(x) that returns how many 1 bits the number has in binary. For example 13 is 1101, so the answer is 3.",
       _starter("int countSetBits(unsigned int x)"),
       [("", "countSetBits(0)", "0"), ("", "countSetBits(7)", "3"), ("", "countSetBits(255)", "8"), ("", "countSetBits(1024)", "1"), ("", "countSetBits(13)", "3")],
       "int countSetBits(unsigned int x) {\n    int c = 0;\n    while (x) {\n        c += x & 1;\n        x >>= 1;\n    }\n    return c;\n}",
       "x & 1 tells you the last bit. Shift right with x >>= 1 to look at the next one."),
    _q("bits", 3, "Power of two",
       "Write isPowerOfTwo(n) that returns true if n is 1, 2, 4, 8, 16 and so on. Zero and negative numbers are not powers of two.",
       _starter("bool isPowerOfTwo(int n)", "false"),
       [("", "isPowerOfTwo(1)", "true"), ("", "isPowerOfTwo(16)", "true"), ("", "isPowerOfTwo(18)", "false"), ("", "isPowerOfTwo(0)", "false"),
        ("", "isPowerOfTwo(1024)", "true"), ("", "isPowerOfTwo(6)", "false"), ("", "isPowerOfTwo(-8)", "false")],
       "bool isPowerOfTwo(int n) {\n    return n > 0 && (n & (n - 1)) == 0;\n}",
       "A power of two has exactly one 1 bit. n & (n - 1) clears the lowest 1 bit."),
]

def seed_code(db):
    have = {t for (t,) in db.query(CodeQuestion.title)}
    db.add_all([CodeQuestion(**q) for q in CODE_QUESTIONS if q["title"] not in have])
    db.commit()
