import numpy as np
import multiprocessing as mp
import time


def compute_part(result_queue, name, matrix, scalar):
    """Обчислює scalar * matrix і кладе в чергу."""
    result = scalar * matrix
    result_queue.put((name, result))


def parallel_matrix_calc(a, b, g, MB, MC, MD):
    """
    MA = a*MB + b*MC + g*MD
    Три процеси паралельно обчислюють кожну частину.
    """
    result_queue = mp.Queue()

    p1 = mp.Process(target=compute_part, args=(result_queue, 'aMB', MB, a))
    p2 = mp.Process(target=compute_part, args=(result_queue, 'bMC', MC, b))
    p3 = mp.Process(target=compute_part, args=(result_queue, 'gMD', MD, g))

    start = time.time()
    for p in (p1, p2, p3):
        p.start()

    parts = {}
    for _ in range(3):
        name, val = result_queue.get()
        parts[name] = val

    for p in (p1, p2, p3):
        p.join()

    elapsed = time.time() - start
    MA = parts['aMB'] + parts['bMC'] + parts['gMD']
    return MA, elapsed
