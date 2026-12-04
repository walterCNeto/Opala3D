"""Tampa do carburador: bocal de ar, ponte-fecho, sede da agulha e entrada de combustível."""
from _auxiliares import carb_tampa
from _comum import principal


def construir():
    return carb_tampa()


if __name__ == "__main__":
    principal("carb_tampa", construir)
