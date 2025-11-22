from django.shortcuts import render

def aira_home(request):
    if request.method == "POST":
        usia = request.POST.get("usia")
        gender = request.POST.get("gender")
        daerah = request.POST.get("daerah")

        return render(request, "aira_home.html", {
            "submitted": True,
            "usia": usia,
            "gender": gender,
            "daerah": daerah,
        })

    return render(request, "aira_home.html")
