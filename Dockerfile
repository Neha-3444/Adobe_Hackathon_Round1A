# Use an official Python runtime as a parent image
FROM python:3.9-slim-buster

# Set the working directory in the container
WORKDIR /app

# Copy the requirements file into the container at /app
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application source code into the container at /app
# Assuming pdf_processor.py and main.py are in a 'src' directory in your host
# If they are directly in the root of your build context, adjust accordingly
COPY pdf_processor.py .
COPY main.py .

# Command to run the application
# This will execute main.py when the container starts
CMD ["python", "main.py"]