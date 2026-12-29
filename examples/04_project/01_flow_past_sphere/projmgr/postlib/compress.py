import pyvicar

pyvicar.assert_api_version("2.0.0", "3.0.0")

mpi_async = False


def post_compress(p):

    c = p.case_cls(p.name)

    c.dump.vtm.read()

    # specify inplace=False to not overwrite the original sub vtrs
    c.dump.vtm.to_binary()
