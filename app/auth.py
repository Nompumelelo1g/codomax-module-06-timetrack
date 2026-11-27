import os

import boto3
from botocore.exceptions import ClientError
from flask import Blueprint, request, jsonify, make_response

auth = Blueprint("auth", __name__)

cognito = boto3.client(
    "cognito-idp",
    region_name=os.getenv("AWS_REGION", "af-south-1")
)

CLIENT_ID = os.getenv("COGNITO_CLIENT_ID")


@auth.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    if not CLIENT_ID:
        return jsonify({"error": "Authentication is not configured"}), 503

    try:
        result = cognito.sign_up(
            ClientId=CLIENT_ID,
            Username=email,
            Password=password,
            UserAttributes=[
                {"Name": "email", "Value": email}
            ]
        )

        return jsonify({
            "message": "Registration successful. Check your email for a confirmation code.",
            "user_confirmed": result["UserConfirmed"]
        }), 201

    except ClientError as error:
        return jsonify({
            "error": error.response["Error"]["Message"]
        }), 400


@auth.route("/confirm", methods=["POST"])
def confirm_registration():
    data = request.get_json(silent=True) or {}

    email = data.get("email")
    code = data.get("code")

    if not email or not code:
        return jsonify({"error": "Email and confirmation code are required"}), 400

    if not CLIENT_ID:
        return jsonify({"error": "Authentication is not configured"}), 503

    try:
        cognito.confirm_sign_up(
            ClientId=CLIENT_ID,
            Username=email,
            ConfirmationCode=code
        )

        return jsonify({"message": "Account confirmed successfully"}), 200

    except ClientError as error:
        return jsonify({
            "error": error.response["Error"]["Message"]
        }), 400


@auth.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    if not CLIENT_ID:
        return jsonify({"error": "Authentication is not configured"}), 503

    try:
        result = cognito.initiate_auth(
            ClientId=CLIENT_ID,
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={
                "USERNAME": email,
                "PASSWORD": password
            }
        )

        tokens = result["AuthenticationResult"]

        response = make_response(jsonify({
            "message": "Login successful"
        }))

        response.set_cookie(
            "timetrack_access_token",
            tokens["AccessToken"],
            httponly=True,
            secure=os.getenv("FLASK_ENV") == "production",
            samesite="Lax"
        )

        return response

    except ClientError as error:
        return jsonify({
            "error": error.response["Error"]["Message"]
        }), 401


@auth.route("/logout", methods=["POST"])
def logout():
    response = make_response(jsonify({
        "message": "Logged out successfully"
    }))

    response.delete_cookie("timetrack_access_token")

    return response
