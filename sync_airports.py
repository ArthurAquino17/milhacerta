from airport_data import sync_airports


if __name__ == "__main__":
    result = sync_airports()
    print(f"Base atualizada: {result['airports']} aeroportos em {result['path']}")
