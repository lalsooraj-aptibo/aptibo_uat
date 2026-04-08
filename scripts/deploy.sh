#!/bin/bash
set -e

AWS_REGION=ap-south-1
ECR_REPO=093711202568.dkr.ecr.ap-south-1.amazonaws.com/aptibo-production
IMAGE_TAG=latest
CONTAINER_NAME=aptibo-production

aws ecr get-login-password --region $AWS_REGION \
 | docker login --username AWS --password-stdin $ECR_REPO

docker pull $ECR_REPO:$IMAGE_TAG

docker stop $CONTAINER_NAME || true
docker rm $CONTAINER_NAME || true

docker run -d \
  --name $CONTAINER_NAME \
  -p 8000:8000 \
  $ECR_REPO:$IMAGE_TAG
