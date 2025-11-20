

from tango import Database


def main() -> None:
    db = Database()
    devices = db.get_device_name("R1/*", "*")
    for name in devices:
        print(name)

    print(f"Total devices under R1: {len(devices)}")


if __name__ == "__main__":
    main()
