from airline_data import sync_airlines


if __name__ == "__main__":
    result = sync_airlines()
    print(f"Base atualizada: {result['airlines']} companhias em {result['path']}")
