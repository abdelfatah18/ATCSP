class CreateComplaintTool:

    @staticmethod
    def execute(context, title, description):
        customer = context["customer"]

        title = (title or "").strip()[:255]
        description = (description or "").strip()

        if not title or not description:
            return {
                "success": False,
                "message": "A title and a description are required.",
            }

        complaint = customer.complaint_set.create(
            title=title,
            description=description,
        )

        return {
            "success": True,
            "message": "Complaint created successfully.",
            "complaint_id": complaint.id,
        }
