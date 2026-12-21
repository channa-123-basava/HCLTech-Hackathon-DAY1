import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "documentation"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Create figure
fig, ax = plt.subplots(figsize=(16, 12))
fig.patch.set_facecolor("#F8FAFC")
ax.set_xlim(0, 16)
ax.set_ylim(0, 12)
ax.axis("off")


# Function to draw boxes
def draw_box(x, y, w, h, title, details, color):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.05",
        facecolor=color,
        edgecolor="#334155",
        linewidth=1.5
    )

    ax.add_patch(box)

    ax.text(
        x + w / 2, y + h - 0.30,
        title,
        ha="center", va="center",
        fontsize=13,
        fontweight="bold",
        color="white"
    )

    ax.text(
        x + w / 2, y + h / 2 - 0.15,
        details,
        ha="center", va="center",
        fontsize=10,
        color="white",
        linespacing=1.5
    )


# Function to draw arrows
def arrow(x1, y1, x2, y2):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="->",
            color="#475569",
            lw=2
        )
    )


# Main title
ax.text(
    8, 11.6,
    "RETAIL SALES DATA WAREHOUSE",
    ha="center",
    fontsize=23,
    fontweight="bold",
    color="#0F172A"
)

ax.text(
    8, 11.15,
    "HCLTech Hackathon | Day 01 | Member 3",
    ha="center",
    fontsize=13,
    color="#475569"
)


# Data source
draw_box(
    3.5, 9.4, 9, 1.3,
    "CLEANED CSV DATASETS - MEMBER 2",
    "Customers | Products | Stores | Sales",
    "#475569"
)


# ETL layer
draw_box(
    3.5, 7.5, 9, 1.4,
    "PYTHON ETL PIPELINE",
    "load_data.py | Pandas | MySQL Connector\n"
    "NULL Handling | Surrogate Key Mapping | Data Loading",
    "#0F766E"
)

arrow(8, 9.4, 8, 8.9)


# Warehouse heading
ax.text(
    8, 7.0,
    "MySQL Database: retail_sales_dwh",
    ha="center",
    fontsize=15,
    fontweight="bold",
    color="#0F172A"
)

arrow(8, 7.5, 8, 6.65)


# Fact table
draw_box(
    6, 3.5, 4, 3.1,
    "Fact_Sales",
    "PK: sales_key\n"
    "FK: customer_key\n"
    "FK: product_key\n"
    "FK: store_key\n"
    "FK: date_key\n"
    "9,985 Records",
    "#1D4ED8"
)


# Customer dimension
draw_box(
    0.5, 5.0, 4, 1.6,
    "Dim_Customer",
    "PK: customer_key\n998 Records",
    "#7C3AED"
)


# Product dimension
draw_box(
    11.5, 5.0, 4, 1.6,
    "Dim_Product",
    "PK: product_key\n198 Records",
    "#7C3AED"
)


# Store dimension
draw_box(
    0.5, 2.8, 4, 1.6,
    "Dim_Store",
    "PK: store_key\n20 Records",
    "#7C3AED"
)


# Date dimension
draw_box(
    11.5, 2.8, 4, 1.6,
    "Dim_Date",
    "PK: date_key\n730 Records",
    "#7C3AED"
)


# Foreign key relationships
arrow(4.5, 5.8, 6, 5.8)
arrow(11.5, 5.8, 10, 5.8)
arrow(4.5, 3.6, 6, 4.0)
arrow(11.5, 3.6, 10, 4.0)


# Validation layer
draw_box(
    3.5, 1.7, 9, 1.1,
    "DATA VALIDATION",
    "11,931 Total Records | 9,985 Fully Linked Transactions",
    "#15803D"
)

arrow(8, 3.5, 8, 2.8)


# Analytics layer
draw_box(
    3.5, 0.2, 9, 1.0,
    "ANALYTICS & REPORTING - MEMBER 4",
    "SQL Queries | Business Insights | Dashboards",
    "#B45309"
)

arrow(8, 1.7, 8, 1.2)


# Save architecture diagram
output_path = OUTPUT_DIR / "architecture.png"

plt.savefig(
    output_path,
    dpi=300,
    bbox_inches="tight",
    facecolor=fig.get_facecolor()
)

plt.close(fig)

print("Architecture diagram generated successfully!")
print(f"Saved at: {output_path}")