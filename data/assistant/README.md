# RaithuMitra AI Assistant Data

This folder contains the offline data used by the AI Assistant.

- `products.json`: Product knowledge shown in the 8-section farmer answer format.
- `aliases.json`: Product names and spelling variants used to recognize a product.
- `keywords.json`: Agriculture keywords used to reject unrelated questions.
- `responses.json`: General advice, non-agriculture replies, and unknown-product safety replies.

After editing these files, restart the Streamlit app so the assistant reloads the data.
