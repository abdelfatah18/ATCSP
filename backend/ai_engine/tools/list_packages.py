from billing.models import Package


class ListPackagesTool:

    @staticmethod
    def execute(context):
        packages = Package.objects.filter(is_active=True)

        return {
            "success": True,
            "packages": [
                {
                    "name": package.name,
                    "price": str(package.price),
                    "data": package.data_capacity,
                    "minutes": package.minutes_capacity,
                    "validity_days": package.validity_days,
                }
                for package in packages
            ],
        }
