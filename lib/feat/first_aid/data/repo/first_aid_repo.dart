import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/first_aid/data/datasource/first_aid_local_datasource.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';

abstract class FirstAidRepo {
  Future<Either<Failure, List<FirstAidItem>>> getFirstAidItems({
    String language = 'ar',
  });
}

class FirstAidRepoImpl implements FirstAidRepo {
  FirstAidRepoImpl(this.localDatasource);

  final FirstAidLocalDatasource localDatasource;

  @override
  Future<Either<Failure, List<FirstAidItem>>> getFirstAidItems({
    String language = 'ar',
  }) async {
    try {
      final allItems = await localDatasource.loadAllItems();
      final targetLang = language.trim().toLowerCase();
      final filtered = allItems
          .where((item) => item.language.toLowerCase() == targetLang)
          .toList(growable: false);
      return Right(filtered);
    } catch (_) {
      return const Left(
        CacheFailure(
          message: 'تعذر تحميل دليل الإسعافات الأولية، يرجى المحاولة مرة أخرى.',
        ),
      );
    }
  }
}
