from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        # Flatten validation errors into a clean message
        data = response.data

        if isinstance(data, dict):
            # Pull out non_field_errors or first field error as main message
            if 'detail' in data:
                message = str(data['detail'])
            elif 'non_field_errors' in data:
                message = data['non_field_errors'][0] if data['non_field_errors'] else 'Validation error'
            else:
                # Pick first field error
                first_key = next(iter(data))
                val = data[first_key]
                if isinstance(val, list):
                    message = f"{first_key}: {val[0]}"
                else:
                    message = f"{first_key}: {val}"

            response.data = {'message': message, 'errors': data}

    return response
