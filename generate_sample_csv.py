from generate_data import generate_diabetes_dataset


def main():
    df = generate_diabetes_dataset(n_days=7)
    output_file = "sample_diabetes_upload.csv"
    df.to_csv(output_file, index=False)
    print(f"Sample CSV created: {output_file}")


if __name__ == "__main__":
    main()
