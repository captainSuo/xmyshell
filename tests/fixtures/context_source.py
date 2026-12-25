if __name__ != "__main__":
    raise RuntimeError("source did not run with __name__ == '__main__'")

source_value = 1


def read_source_value():
    return source_value
