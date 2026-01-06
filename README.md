Non-touching consecutive ones
=============================
OEIS sequence A145789 is the number of $n \times n$ 0/1 matrices so
that all 1's are either in a 1 by 4 sequence or in a 4 by 1 sequence
and none of these touch each other.

We can pose this as an independent set problem:

The vertices of the graph correspond to segments of length 4 in the $n
\times n$ grid (either vertical or horizontal). There will be an edge
between two such if they either intersect or are adjacent to one
another. Then an admissible set is an independent set of the graph.

A rough calculation of the degrees yields the following:

Each segment either intersects or borders with 16 others in the same
direction: segments starting with $(i,j)$ and $(i,j')$ will either
border or intersect iff $|j-j'| <= 8 = 2\times 4$. They will also
intersect or border with a segment in the other direction with
$4 \times 9$ ways: a horizontal segment starting at $(i,j)$
will intersect or border on a vertical segment starting
at $(i',j')$ iff $j \le j' < j + 4$ and $|i-i'| \le 4$. There
are edge cases where the degree is smaller, but the general degree
is $36 + 16 = 52$.

Can we parsimoniously describe them in CNF, and then convert that
to a BDD? A possible encoding is the following:

Here's how we can do it. We have a boolean variable $x_{i,j}$ for each
square $(i,j)$. For each edge in the above graph, we have one clause
of form $\bigvee_{t \in S} \overline{x_t}$, where $S$ is the union of
the squares implied by the two end points of $S$. If an endpoint
corresponds to a horizontal segment starting at $(i,j)$ then the set
associated with that endpoint is $\{(i,j+k) : 0 \le k < 4\}$. It is
similar for a vertical segment. We also need constraints which state
that each marked square is contained in a segment of length 4.

Perhaps the following:
1) If $(i,0)$ is present then $(i,k)$ for $1 \le k < 4$ and not
$(i,4)$
2) If $j > 0$ if $(i,j-1)$ is not present and $(i,j)$ is then
the same as the above. This takes care of forbidden pairs
in the same row/column.

We should border the top/bottom/left/right with row/column of 0's.
Then we don't need the above special cases.

We then only need conflicts for adjacent rows/columns and
column intersect row.

For each location $(i,j)$:
$x_{i,j}$ is the value of the location (0/1)
$c_{i,j,k}$ for $k=1,2,3,4$ indicates that $(i,j)$ is the $k-th$
element in the horizontal sequence ($c_{i,j,k} \Rightarrow x_{i,j}$).
$d_{i,j,k}$ for $k=1,2,3,4$ indicates that $(i,j)$ is the $k-th$
element in the vertical sequence ($d_{i,j,k} \Rightarrow x_{i,j}$).

$c_{i,j,k} \Rightarrow c_{i+1,j,k+1}$ if $k=1,2,3$
$c_{i,j,1} \Rightarrow \neg x_{i-1,j}$ if $i > 0$
$c_{i,j,4} \Rightarrow \neg x_{i+1,j}$ if $i < n-1$
$d_{i,j,k} \Rightarrow d_{i,j+1,k+1}$ if $k=1,2,3$
$d_{i,j,1} \Rightarrow \neg y_{i,j-1}$ if $j > 0$
$d_{i,j,4} \Rightarrow \neg x_{i,j+1}$ if $j < n-1$

Now for nontouching:

Let $y_{i,j}$ be true if and only if $(i,j)$ is the starting location
of a horizontal 4 long sequence. Similarly for $z_{i,j}$ for a
vertical sequence. For nontouching horizontal, this means
that $(i-1,j+k)$ and $(i+1,j+k)$ are not occupied for
$k=0,1,2,3$ and $(i,j-1)$ and $(i,j+4)$ are not occupied. Similarly
for vertical (where coordinates are transposed).

Let $s$ denote the length of the segment.

Note $(i,j)$ is the start of a horizontal segement, if and only if
$(i,j)$ is occupied and
either
1) j=0 and $(i,j+k)$ is occupied for $0 \le k < s$.
2) m-s > j > 0 and $(i,j-1)$ is unoccupied and $(i,j+k)$ is occupied
for $0 \le k < s$.
