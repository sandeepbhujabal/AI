RECORD_EMAIL_TOOL = {
    "name": "record_email",
    "description": "Use this tool to record that user provided their email address.",
    "parameters": {
        "type": "object",
        "properties": {
            "email": {
                "type": "string",
                "description": "The email address provided by the user.",
            }
        },
        "required": ["email"],
        "additionalProperties": False,
    },
}
