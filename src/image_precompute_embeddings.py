import os
import pandas as pd
import numpy as np
from PIL import Image
from sentence_transformers import SentenceTransformer
import torch
from pathlib import Path
from tqdm import tqdm
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_and_process_images(folder_path, model, batch_size=32, supported_formats=None):
    if supported_formats is None:
        supported_formats = [".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"]

    image_files = []
    folder_path = Path(folder_path)

    for ext in supported_formats:
        image_files.extend(folder_path.glob(f"*{ext}"))

    if not image_files:
        raise ValueError(f"No images found in {folder_path}")

    logger.info(f"Found {len(image_files)} images")

    all_data = []

    for i in tqdm(range(0, len(image_files), batch_size), desc="Processing batches"):
        batch_files = image_files[i : i + batch_size]
        batch_images = []
        batch_filenames = []

        # Load batch of images
        for img_path in batch_files:
            try:
                # Load and convert image
                img = Image.open(img_path).convert("RGB")
                batch_images.append(img)
                batch_filenames.append(img_path.name)

            except Exception as e:
                logger.warning(f"Failed to load {img_path}: {e}")
                continue

        if not batch_images:
            continue

        try:
            embeddings = model.encode(batch_images, convert_to_numpy=True)

            # Add to results
            for j, embedding in enumerate(embeddings):
                all_data.append(
                    {
                        "id": batch_filenames[j],
                        "embedding": embedding.tolist(),  # Convert numpy array to list for parquet
                    }
                )

        except Exception as e:
            logger.error(f"Failed to compute embeddings for batch: {e}")
            continue

    return pd.DataFrame(all_data)


def save_embeddings_to_parquet(
    folder_path, output_file, model_name="clip-ViT-L-14", batch_size=32
):

    logger.info(f"Loading model: {model_name}")

    # Load the model
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = SentenceTransformer(model_name, device=device)

    logger.info(f"Using device: {device}")

    # Process images
    df = load_and_process_images(folder_path, model, batch_size)

    if df.empty:
        logger.error("No images were processed successfully")
        return

    # Save to parquet
    logger.info(f"Saving {len(df)} embeddings to {output_file}")
    df.to_parquet(output_file, index=False)

    # Print summary
    logger.info(f"Successfully processed {len(df)} images")
    logger.info(f"Output saved to: {output_file}")

    return df


def load_embeddings_from_parquet(parquet_file):
    df = pd.read_parquet(parquet_file)

    if "embedding" in df.columns and isinstance(df["embedding"].iloc[0], list):
        df["embedding_array"] = df["embedding"].apply(np.array)

    return df


if __name__ == "__main__":
    IMAGES_FOLDER = "data/images/images"
    OUTPUT_FILE = "data/image_embeddings.parquet"
    MODEL_NAME = "clip-ViT-L-14"
    BATCH_SIZE = 32

    try:
        df = save_embeddings_to_parquet(
            folder_path=IMAGES_FOLDER,
            output_file=OUTPUT_FILE,
            model_name=MODEL_NAME,
            batch_size=BATCH_SIZE,
        )

        print(f"\n✅ Success! Processed {len(df)} images")
        print(f"📁 Output saved to: {OUTPUT_FILE}")
        print(f"💾 File size: {os.path.getsize(OUTPUT_FILE) / (1024*1024):.1f} MB")

        # Example: Load and verify the data
        print("\n🔍 Verifying saved data...")
        loaded_df = load_embeddings_from_parquet(OUTPUT_FILE)
        print(f"Loaded {len(loaded_df)} records")
        print(f"Columns: {list(loaded_df.columns)}")

    except Exception as e:
        logger.error(f"Error    : {e}")


# Additional utility functions
def search_similar_images(query_embedding, embeddings_df, top_k=5):
    """
    Find most similar images to a query embedding

    Args:
        query_embedding: Query image embedding (numpy array or list)
        embeddings_df: DataFrame with embeddings
        top_k: Number of similar images to return

    Returns:
        pd.DataFrame: Top-k similar images with similarity scores
    """
    from sklearn.metrics.pairwise import cosine_similarity

    # Convert query to numpy array if needed
    if isinstance(query_embedding, list):
        query_embedding = np.array(query_embedding)

    # Convert embeddings to numpy array
    embeddings_matrix = np.vstack(embeddings_df["embedding"].values)

    # Compute similarities
    similarities = cosine_similarity([query_embedding], embeddings_matrix)[0]

    # Get top-k results
    top_indices = np.argsort(similarities)[::-1][:top_k]

    result_df = embeddings_df.iloc[top_indices].copy()
    result_df["similarity_score"] = similarities[top_indices]

    return result_df
