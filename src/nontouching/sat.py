"""
  SAT model of nontouching
"""
from typing import Iterable, List, Tuple
from functools import partial
from itertools import product
import networkx as nx
from pysat.formula import IDPool, CNF
from pysat.solvers import Solver

CLAUSE = List[int]
COORD = Tuple[int, int]

def segment_graph(num: int, mnum: int, size: int) -> nx.Graph:
    """
      Create the graph whose vertices are labeled with either
      r[i,j] indicating the start of a segment of size s,
      horizontally from (i,j), or c[i,j] with the same vertically.

      An edge appears if the two segments touch or intersect.

      An independent set in this graph corresponds to a solution to
      OEIS sequence A145789.

      For convenience we generate edges to vertices which will
      not be in the final graph, and then restrict at the end.
    """

    def horizontal_touch(coord: COORD) -> Iterable[COORD]:
        """
          Generate all the horizontal coordinates that touch
          and are > the present one
        """
        yield from ((coord[0], coord[1] + _) for _ in range(1, size + 1))
        yield from ((coord[0] + 1, coord[1] + _) for _ in range(- size + 1, size))

    def vertical_touch(coord: COORD) -> Iterable[COORD]:
        """
          Generate all the vertical coordinates that touch
          and are > the present one
        """
        yield from ((coord[0] + _, coord[1]) for _ in range(1, size + 1))
        yield from ((coord[0] + _, coord[1] + 1) for _ in range(- size + 1, size))

    def cross_touch(coord: COORD) -> Iterable[COORD]:
        """
          Given the start of a horizontal segment, generate all vertical
          segments touching it.
        """
        # Touching on the inside
        yield from ((coord[0] + _[0], coord[1] + _[1]) for _ in
                    product(range(-size, 2), range(size)))
        # touching on either end
        # First coordinate in range(-size + 1, 1)
        yield from ((coord[0] + _[0], coord[1] + _[1]) for _ in
                    product(range(-size + 1, 1) , [-1,size]))

    gph = nx.Graph()
    horizontal_nodes = list(product(range(num), range(mnum - size + 1)))
    for coord in horizontal_nodes:

        for other in horizontal_touch(coord):
            gph.add_edge(('r',) + coord, ('r',) + other)
        for other in cross_touch(coord):
            gph.add_edge(('r',) + coord, ('c',) + other)
    vertical_nodes = list(product(range(num - size + 1), range(mnum)))
    for coord in vertical_nodes:
        for other in vertical_touch(coord):
            gph.add_edge(('c',) + coord, (('c',) + other))

    # restrict the graph: use subgraph and copy
    good_nodes = [('r',) + _ for _ in horizontal_nodes] + [('c',) + _ for _ in vertical_nodes]
    return gph.subgraph(good_nodes).copy()

def naive_model(pool: IDPool, gph: nx.Graph) -> Iterable[CLAUSE]:
    """
      Create the naive model for independent set:

      For each edge add a clause saying that both end points
      can't be in the set.
    """
    yield from ([- pool.id(_[0]), - pool.id(_[1])]
                for _ in gph.edges)

def graph_model(num: int, xnum: int = 0, size: int = 4) -> Tuple[CNF, IDPool]:

    mnum = xnum if xnum > 0 else num
    pool = IDPool()
    cnf = CNF()
    cnf.extend(naive_model(pool, segment_graph(num, mnum, size)))
    return cnf, pool

def inside(dims: Tuple[int, int], coord: Tuple[int, int]) -> bool:

    return (coord[0] >= 0
            and coord[0] < dims[0]
            and coord[1] >= 0
            and coord[1] < dims[1])

def nontouching_model(pool: IDPool, num: int, mnum: int, size: int) -> Iterable[CLAUSE]:
    """
      In an m by n rectangle we want to count all configurations of red/black squares
      where the red squares are in horizontal/vertical segments of length size
      and no two segments touch each other.

      We encode a vertical segment by its start at (i,j), by saying that
      (i-1,j) is black and (i,j) is red. We then have implications for the
      next size  squares: size - 1 are red, and the one following is black.
      Similarly for horizontal.

      We also need a variable r[i,j]: if true, then this square can be the
      start of horizontal segment, if false, it can be the start of a vertical
      segment. Note that it is not allowed for it to be the start of both.

      In order not to clutter up the code with edge cases, we allow reference
      to points outside of the board. Afterwards, we set all those spaces to
      black.
    """

    print(f'board: {num} x {mnum}')

    valid = partial(inside, (num, mnum))
    # r[i,j]: Indicate whether this is a row/column start

    def is_row_start(coord: Tuple[int, int]) -> CLAUSE:
        ixx, jxx = coord
        # ~ (r[i,j] AND ~x[i,j-1] AND x[i,j])
        return [- pool.id(('r', ixx, jxx)),
                pool.id(('x', ixx, jxx - 1)),
                - pool.id(('x', ixx, jxx))]

    def is_col_start(coord: Tuple[int, int]) -> CLAUSE:
        # ~ (~r[i,j] AND ~x[i-1,j] AND x[i,j])
        ixx, jxx = coord
        return [ pool.id(('r', ixx, jxx)),
                pool.id(('x', ixx - 1, jxx - 1)),
                - pool.id(('x', ixx, jxx))]
    # Structural
    # We generate clauses, and then find points outside the board
    # and set them to 0
    # (i,j) is the start of a horizontal segment <===> (i,j-1): 0, (i,j): 1
    # (i,j) is the start of a vertical segment <===> (i-1,j): 0, (i,j): 1
    # Rows
    # legal start of row segment
    row_start = set(product(range(num), range(mnum - size + 1)))
    # legal start of column segment
    col_start = set(product(range(num - size + 1), range(mnum)))


    for ind, jind in row_start:
        prefix = is_row_start((ind, jind))
        # if horizontal segment start at (i,j) fill in the rest, plus empty at end
        yield from (prefix + [pool.id(('x', ind, jind + _))]
                    for _ in range(1, size))
        yield from (prefix + [pool.id(('r', ind, jind + _))]
                    for _ in range(1, size))
        yield prefix + [-pool.id(('x', ind, jind + size))]
        # Find adjacent row: next row (previous row taken care of)
        adj = set(product([ind + 1], range(jind - size + 1, jind + size)))
        yield from (prefix + _ for _ in map(is_row_start, adj.intersection(row_start)))
    # Columns
    for ind, jind in col_start:
        prefix = is_col_start((ind, jind))
        # if vertical segment start at (i,j) fill in the rest, plus empty at end
        yield from (prefix + [pool.id(('x', ind + _, jind))]
                    for _ in range(1, size))
        yield from (prefix + [- pool.id(('r', ind + _, jind))]
                    for _ in range(1, size))
        yield prefix + [-pool.id(('x', ind + size, jind))]
        # Rule out adjacent columns
        adj = set(product(range(ind - size + 1, ind + size),[jind + 1]))
        yield from (prefix + _ for _ in map(is_col_start, adj.intersection(col_start)))

    # Rule out extraneous r values: if x[i,j] = 0 set r[i,j] = 0
    yield from ([ pool.id(('x', ind, jind)), - pool.id(('r', ind, jind))]
                 for ind, jind in product(range(num), range(mnum)))

    # Now the row/column pairs
    for ind, jind in row_start:
        # If a row starts at (i,j), find all possible bordering columns.
        # Columns in one of the columns covered by this row segment
        inner = set(product(range(ind - size, ind + 2),
                            range(jind, jind + size)))
        # Note: if the column starts in row i, the setting of r[i,j]
        # doesn't matter: if it's 0 the column will be ruled out
        # if it's 1, the conflict is ignored.
        # columns on the border of the horizontal range
        outer = set(product(range(ind - size + 1, ind + 1),
                            [jind - 1, jind + size]))
        this_row = is_row_start((ind, jind))
        
        yield from (this_row + _ for _ in map(is_col_start,
                                              inner.union(outer).intersection(col_start)))

    # Now 0 out things not in the board
    yield from ([- bvar] for bobj, bvar in pool.obj2id.items()
                if isinstance(bobj, tuple) and bobj[0] == 'x' and not valid(bobj[1:]))
       
def nontouching_cnf(num: int, xnum: int = 0, size: int = 4) -> Tuple[CNF, IDPool]:

    cnf = CNF()
    pool = IDPool()
    mnum = num if xnum == 0 else xnum

    cnf.extend(nontouching_model(pool, num, mnum, size))
    return cnf, pool

def nontouching_solutions(num: int, xnum: int = 0, size: int = 4,
                          naive: bool = True,
                          solver_name = 'cd195') -> Iterable[List[str]]:

    mnum = xnum if xnum > 0 else num
    if naive:
        cnf, pool = graph_model(num, mnum, size)
    else:
        cnf, pool = nontouching_cnf(num, xnum = xnum, size = size)
    print(f'variables = {cnf.nv}, clauses = {len(cnf.clauses)}')
    with Solver(name = solver_name, bootstrap_with = cnf) as mysolve:
        last_model = None
        for model in mysolve.enum_models():

            if last_model is not None and set(model) == last_model:
                print("Repeated solution: {last_model}!")
            last_model = set(model)
            pos = [pool.obj(_) for _ in model if _ > 0]
            yield [_ for _ in pos if _ is not None]
            # occupied = [_[1:] for _ in pos if _ is not None and _[0] == 'x']
            # print(occupied)
            # blank = [ mnum * [' '] for _ in range(num)]
            # for ind, jind in occupied:
            #     blank[ind][jind] = 'X'

            # yield [''.join(_) for _ in blank]
