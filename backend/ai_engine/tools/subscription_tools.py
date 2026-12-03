def renew_package(context):

    subscription = context.get("subscription")

    if subscription is None:

        return {

            "success": False

        }

    return {

        "success": True,

        "package": subscription.package_name,

        "message": "Package renewed successfully"

    }