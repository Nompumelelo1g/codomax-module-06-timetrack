import os
from functools import wraps

import boto3
import jwt
from jwt import PyJWKClient
from botocore.exceptions import ClientError
from flask import Blueprint, request, jsonify, make_response, g

auth = Blueprint("auth", __name__)

cognito = boto3.client(
    "cognito-idp",
    region_name=os.getenv("AWS_REGION", "af-south-1")
)

CLIENT_ID = os.getenv("COGNITO_CLIENT_ID")

USER_POOL_ID = os.getenv("COGNITO_USER_POOL_ID")

JWKS_URL = (
    f"https://cognito-idp.{os.getenv('AWS_REGION', 'af-south-1')}.amazonaws.com/"
    f"{USER_POOL_ID}/.well-known/jwks.json"
)

jwks_client = PyJWKClient(JWKS_URL)
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        token = request.cookies.get("timetrack_access_token")

        if not token:
            return jsonify({"error": "Authentication required"}), 401

        try:
            signing_key = jwks_client.get_signing_key_from_jwt(token)

            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=(
                    f"https://cognito-idp.{os.getenv('AWS_REGION', 'af-south-1')}"
                    f".amazonaws.com/{USER_POOL_ID}"
                ),
                options={"verify_aud": False},
                leeway=0
            )

            if claims.get("token_use") != "access":
                return jsonify({"error": "Invalid token type"}), 401

            if claims.get("client_id") != CLIENT_ID:
                return jsonify({"error": "Invalid token client"}), 401

            g.user_id = claims["sub"]

        except (jwt.InvalidTokenError, jwt.PyJWKClientError, KeyError):
            return jsonify({"error": "Invalid or expired token"}), 401

        return function(*args, **kwargs)

    return wrapper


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
