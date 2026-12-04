from app.retrieval import build_index, Retrieval

if __name__ == "__main__":
    print("Indexed", build_index(), "policy documents in Chroma (384-D, cosine).")
    print(
        "Refund-only example:",
        Retrieval().dense("When will my refund arrive?", category="RF"),
    )
