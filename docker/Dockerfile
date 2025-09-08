# We use Python (for ETL) and MySQL client (to connect to the database)
FROM python:3.11-slim

# Set the working directory inside the container
WORKDIR /app

# Copy requirements (we can add more later if needed)
COPY requirements.txt .

# Install libraries
RUN pip install --no-cache-dir -r requirements.txt

# Copy code into /app
COPY . .

# Default command
CMD ["bash"]
