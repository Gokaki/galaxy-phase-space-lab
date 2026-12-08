from dataclasses import asdict, dataclass

@dataclass(frozen=True)
class UnitSystem:
    """Use kpc, solar mass and km/s; internal time is derived from length divided by velocity."""
    length: str = 'kpc'
    mass: str = 'Msun'
    velocity: str = 'km/s'
    time: str = 'kpc/(km/s)'
    time_in_myr: float = 977.7922216807892
    G: float = 4.30091727003628e-06

    def myr_to_internal(self, value: float) -> float:
        return value / self.time_in_myr

    def internal_to_myr(self, value: float) -> float:
        return value * self.time_in_myr

    def metadata(self) -> dict:
        return asdict(self)
