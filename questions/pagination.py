from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator


def paginate(objects_list, request, per_page=10):
    paginator = Paginator(objects_list, per_page)
    try:
        page = paginator.page(request.GET.get("page"))
    except (PageNotAnInteger, EmptyPage):
        page = paginator.page(1)
    page.navigation = paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1)
    return page
