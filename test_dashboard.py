from dashboard import find_index

times = ["12:00", "11:00", "10:00"]


def test_find_index_1():
    assert find_index(times, "11:00") == 1


def test_find_index_2():
    assert find_index(times, "12:00") == 0


def test_find_index_3():
    assert find_index(times, "00:00") is None


def test_find_index_4():
    assert find_index([], "11:00") is None


test_find_index_1()
test_find_index_2()
test_find_index_3()
test_find_index_4()
